"""FastAPI app. Binds to 127.0.0.1; rejects foreign Host/Origin headers (DNS-rebinding/CSRF)."""
from __future__ import annotations

import json
import hmac
import os
import platform
import secrets
import shutil
import subprocess
from pathlib import Path
from urllib.parse import urlparse

from fastapi import FastAPI, File, Form, HTTPException, Request, Response, UploadFile
from fastapi.responses import JSONResponse, PlainTextResponse, HTMLResponse
from pydantic import BaseModel, Field, ValidationError
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from . import DISCLAIMER, __version__, chem, name_resolver, reference_data, retro, reports, screening
from .config import Settings, get_settings
from .db import AuditLog, Compound, Database, EvidenceItem, Job, Project, ScreeningResult, Setting
from .evidence import EvidenceClient, EvidenceError, ExternalSearchBlocked, is_stale

LOCAL_HOSTS = {"127.0.0.1", "localhost", "::1", "testserver"}
MAX_UPLOAD_BYTES = 20 * 1024 * 1024


async def _read_upload_limited(file: UploadFile) -> bytes:
    data = await file.read(MAX_UPLOAD_BYTES + 1)
    if len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(413, "File too large")
    return data


def get_api_key() -> str | None:
    try:
        import keyring
        k = keyring.get_password("retrosynth", "search_api_key")
        if k:
            return k
    except Exception:
        pass
    return os.environ.get("RETROSYNTH_SEARCH_API_KEY") or None


class SmilesIn(BaseModel):
    smiles: str = Field(max_length=5000)
    name: str | None = Field(default=None, max_length=300)
    save: bool = False
    project_id: int | None = None


class ProjectIn(BaseModel):
    name: str = Field(min_length=1, max_length=200)


class ProjectImportCompoundIn(BaseModel):
    name: str | None = Field(default=None, max_length=300)
    smiles: str = Field(max_length=5000)


class ProjectImportIn(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    compounds: list[ProjectImportCompoundIn] = Field(min_length=1, max_length=250)
    jobs: list[dict] = Field(default_factory=list, max_length=1000)


class NameResolveIn(BaseModel):
    name: str = Field(min_length=1, max_length=300)


class ScreenIn(BaseModel):
    smiles: str = Field(max_length=5000)
    name: str | None = None
    cas: str | None = None
    source_identifier: str | None = None


class SearchIn(BaseModel):
    query: str = Field(min_length=2, max_length=300)
    confirmed: bool = False
    refresh: bool = False


class RetroIn(BaseModel):
    smiles: str = Field(max_length=5000)
    starter_smiles: list[str] | None = Field(default=None, max_length=250)
    project_id: int | None = None
    iteration_limit: int | None = None
    time_limit: int | None = None
    max_transforms: int | None = None


class SettingsIn(BaseModel):
    local_only: bool | None = None
    external_search_enabled: bool | None = None


class ApiKeyIn(BaseModel):
    api_key: str = Field(min_length=1, max_length=512)


def create_app(settings: Settings | None = None, db: Database | None = None,
               evidence_transport=None) -> FastAPI:
    settings = settings or get_settings()
    settings.ensure_dirs()
    db = db or Database(settings.db_path)
    jobs = retro.JobRunner(settings, db)
    app = FastAPI(title="Retrosynth", version=__version__)
    app.state.settings, app.state.db = settings, db
    app.state.api_token = secrets.token_urlsafe(32)

    # persisted privacy settings override defaults (defaults are the safest values)
    with db.session() as s:
        for key in ("local_only", "external_search_enabled"):
            row = s.get(Setting, key)
            if row:
                setattr(settings, key, row.value == "true")

    def evidence_client() -> EvidenceClient:
        return EvidenceClient(settings, db, get_api_key(), transport=evidence_transport)

    @app.middleware("http")
    async def local_only_guard(request: Request, call_next):
        try:
            host = urlparse(f"//{request.headers.get('host', '')}").hostname
        except ValueError:
            host = None
        if host not in LOCAL_HOSTS:
            return JSONResponse({"detail": "Forbidden host"}, status_code=403)
        if request.method not in ("GET", "HEAD", "OPTIONS"):
            origin = request.headers.get("origin")
            if origin:
                try:
                    origin_host = urlparse(origin).hostname
                except ValueError:
                    origin_host = None
                if origin_host not in {"127.0.0.1", "localhost", "::1"}:
                    return JSONResponse({"detail": "Forbidden origin"}, status_code=403)
        if request.url.path.startswith("/api/") and request.url.path != "/api/session":
            authorization = request.headers.get("authorization", "")
            supplied = authorization[7:].encode("utf-8") if authorization.startswith("Bearer ") else b""
            expected = app.state.api_token.encode("utf-8")
            if not hmac.compare_digest(supplied, expected):
                return JSONResponse({"detail": "Missing or invalid local API token"}, status_code=401)
        return await call_next(request)

    @app.get("/api/session")
    def session_token(response: Response):
        response.headers["Cache-Control"] = "no-store"
        return {"token": app.state.api_token}

    # ---- status -------------------------------------------------------------------------
    @app.get("/api/status")
    def status():
        diag = retro.diagnostics(settings)
        with db.session() as s:
            n = screening.active_record_count(s)
        warnings = []
        if n == 0:
            warnings.append("No reference data loaded: screening returns UNKNOWN for everything.")
        if not diag.ready:
            warnings.extend(diag.messages)
        return {"version": __version__, "disclaimer": DISCLAIMER, "local_only": settings.local_only,
                "external_search_enabled": settings.external_search_enabled,
                "reference_records": n, "retrosynthesis": diag.to_dict(), "warnings": warnings,
                "hardware": hardware_info(), "data_home": str(settings.home)}

    @app.get("/api/diagnostics/retrosynthesis")
    def diagnostics():
        return retro.diagnostics(settings).to_dict()

    # ---- molecules ----------------------------------------------------------------------
    @app.get("/api/projects")
    def list_projects():
        with db.session() as s:
            rows = s.execute(
                select(Project.id, Project.name, Project.created_at,
                       func.count(func.distinct(Compound.id)), func.count(func.distinct(Job.id)))
                .outerjoin(Compound, Compound.project_id == Project.id)
                .outerjoin(Job, Job.project_id == Project.id)
                .group_by(Project.id)
                .order_by(Project.id.desc())
            ).all()
            return [
                {"id": project_id, "name": name, "created_at": created_at.isoformat(),
                 "compound_count": compound_count, "job_count": job_count}
                for project_id, name, created_at, compound_count, job_count in rows
            ]

    @app.post("/api/projects")
    def create_project(body: ProjectIn):
        name = body.name.strip()
        if not name:
            raise HTTPException(422, "Project name cannot be blank.")
        try:
            with db.session() as s:
                project = Project(name=name)
                s.add(project)
                s.flush()
                return {"id": project.id, "name": project.name, "created_at": project.created_at.isoformat()}
        except IntegrityError as exc:
            raise HTTPException(409, "A project with that name already exists.") from exc

    @app.get("/api/projects/{project_id}")
    def get_project(project_id: int):
        with db.session() as s:
            project = s.get(Project, project_id)
            if project is None:
                raise HTTPException(404, "Project not found.")
            compounds = s.scalars(
                select(Compound).where(Compound.project_id == project_id).order_by(Compound.created_at.desc())
            ).all()
            jobs = s.scalars(
                select(Job).where(Job.project_id == project_id).order_by(Job.created_at.desc())
            ).all()
            return {
                "id": project.id,
                "name": project.name,
                "created_at": project.created_at.isoformat(),
                "compounds": [
                    {"id": compound.id, "name": compound.name, "smiles": compound.canonical_smiles,
                     "formula": compound.formula, "inchikey": compound.inchikey,
                     "created_at": compound.created_at.isoformat()}
                    for compound in compounds
                ],
                "jobs": [
                    {"id": job.id, "status": job.status, "target": job.target_smiles,
                     "error": job.error, "created_at": job.created_at.isoformat(),
                     "finished_at": job.finished_at.isoformat() if job.finished_at else None}
                    for job in jobs
                ],
            }

    @app.post("/api/projects/import")
    async def import_project(file: UploadFile = File(...)):
        data = await _read_upload_limited(file)
        try:
            payload = json.loads(data.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise HTTPException(400, "Project file must contain valid UTF-8 JSON.") from exc
        try:
            body = ProjectImportIn.model_validate(payload)
        except ValidationError as exc:
            raise HTTPException(
                422,
                {"message": "Invalid project export.", "errors": exc.errors(include_input=False)},
            ) from exc

        name = body.name.strip()
        if not name:
            raise HTTPException(422, "Project name cannot be blank.")
        validated = []
        for index, compound in enumerate(body.compounds, start=1):
            record = chem.validate_smiles(compound.smiles)
            if not record.valid:
                raise HTTPException(422, f"Project compound {index} is invalid: {record.error}")
            validated.append((compound.name, compound.smiles, record))

        try:
            with db.session() as s:
                project = Project(name=name)
                s.add(project)
                s.flush()
                for compound_name, input_smiles, record in validated:
                    s.add(Compound(
                        project_id=project.id,
                        input_smiles=input_smiles,
                        canonical_smiles=record.canonical_smiles,
                        inchikey=record.inchikey,
                        formula=record.formula,
                        mol_weight=record.mol_weight,
                        name=compound_name,
                    ))
                project_id = project.id
        except IntegrityError as exc:
            raise HTTPException(409, "A project with that name already exists.") from exc

        db.audit("project_imported", {
            "project_id": project_id,
            "compound_count": len(validated),
            "search_history_not_restored": len(body.jobs),
        })
        return {
            "id": project_id,
            "name": name,
            "imported_compounds": len(validated),
            "search_history_not_restored": len(body.jobs),
        }

    @app.delete("/api/projects/{project_id}")
    def delete_project(project_id: int):
        with db.session() as s:
            project = s.get(Project, project_id)
            if project is None:
                raise HTTPException(404, "Project not found.")
            compounds = s.scalars(select(Compound).where(Compound.project_id == project_id)).all()
            for compound in compounds:
                compound.project_id = None
            jobs = s.scalars(select(Job).where(Job.project_id == project_id)).all()
            for job in jobs:
                job.project_id = None
            s.delete(project)
            result = {"ok": True, "preserved_compounds": len(compounds), "preserved_jobs": len(jobs)}
        db.audit("project_deleted", {"project_id": project_id, **result})
        return result

    @app.post("/api/molecule/validate")
    def validate(body: SmilesIn):
        rec = chem.validate_smiles(body.smiles, with_svg=True)
        out = rec.to_dict()
        if body.project_id is not None and not body.save:
            raise HTTPException(422, "Save the molecule to associate it with a project.")
        if rec.valid and body.save:
            with db.session() as s:
                if body.project_id is not None and s.get(Project, body.project_id) is None:
                    raise HTTPException(404, "Project not found.")
                c = Compound(input_smiles=rec.input, canonical_smiles=rec.canonical_smiles,
                             inchikey=rec.inchikey, formula=rec.formula, mol_weight=rec.mol_weight,
                             name=body.name, project_id=body.project_id)
                s.add(c)
                s.flush()
                out["compound_id"] = c.id
        return out

    @app.post("/api/molecule/resolve-name")
    def resolve_chemical_name(body: NameResolveIn):
        try:
            smiles, warning = name_resolver.resolve_name(body.name, settings.opsin_jar)
        except name_resolver.NameResolverUnavailable as exc:
            raise HTTPException(503, str(exc))
        except name_resolver.NameResolutionError as exc:
            raise HTTPException(422, str(exc))
        rec = chem.validate_smiles(smiles)
        if not rec.valid:
            raise HTTPException(502, f"Local name converter returned an invalid SMILES: {rec.error}")
        return {
            "name": body.name.strip(),
            "smiles": rec.canonical_smiles,
            "formula": rec.formula,
            "warning": warning,
        }

    @app.post("/api/molecule/import")
    async def import_molecules(file: UploadFile = File(...)):
        data = await _read_upload_limited(file)
        name = (file.filename or "").lower()
        text = data.decode("utf-8", errors="replace")
        if name.endswith((".sdf", ".sd")):
            recs = chem.parse_sdf_text(text)
        elif name.endswith(".mol"):
            recs = [chem.validate_molblock(text)]
        elif name.endswith((".csv", ".smi", ".txt")):
            first = [ln.split(",")[0].split()[0] for ln in text.splitlines()[:1000] if ln.strip()]
            if name.endswith(".csv") and first and first[0].lower() in {"smiles", "smile"}:
                first = first[1:]
            recs = [chem.validate_smiles(x) for x in first]
        else:
            raise HTTPException(400, "Unsupported file type (use .sdf, .mol, .csv, .smi, .txt)")
        return {"count": len(recs), "records": [r.to_dict() for r in recs]}

    # ---- screening ----------------------------------------------------------------------
    def _screen_one(s, smiles: str, name=None, cas=None, source_identifier=None) -> dict:
        rec = chem.validate_smiles(smiles)
        if not rec.valid:
            raise HTTPException(422, f"Invalid structure: {rec.error}")
        if cas and not screening.valid_cas(cas):
            raise HTTPException(422, "CAS number fails checksum validation")
        res = screening.screen(s, inchikey=rec.inchikey, cas=cas, source_identifier=source_identifier,
                               name=name)
        out = {"smiles": smiles, "name": name, "validation_status": "valid",
               "canonical_smiles": rec.canonical_smiles,
               "formula": rec.formula, "mol_weight": rec.mol_weight, "inchikey": rec.inchikey,
               "screen": res.to_dict(), "reviewed": False,
               "fragment_note": rec.normalization_changes}
        return out

    @app.post("/api/screen")
    def screen_compound(body: ScreenIn):
        with db.session() as s:
            out = _screen_one(s, body.smiles, body.name, body.cas, body.source_identifier)
            row = ScreeningResult(status=out["screen"]["status"], detail_json=json.dumps(out))
            s.add(row)
            s.flush()
            out["screening_id"] = row.id
        out["overall"] = reports.overall_label([out])
        return out

    @app.post("/api/screen/{screening_id}/review")
    def mark_reviewed(screening_id: int, note: str = Form("")):
        with db.session() as s:
            row = s.get(ScreeningResult, screening_id)
            if row is None:
                raise HTTPException(404, "Not found")
            row.reviewed, row.reviewer_note = True, note
        db.audit("screening_reviewed", {"id": screening_id, "note": note})
        return {"ok": True}

    # ---- reference data -----------------------------------------------------------------
    @app.get("/api/reference/snapshots")
    def snapshots():
        return reference_data.list_snapshots(db)

    @app.post("/api/reference/import")
    async def import_reference(file: UploadFile = File(...), label: str = Form(...),
                               is_sample: bool = Form(False)):
        data = await _read_upload_limited(file)
        try:
            rep = reference_data.import_reference(db, data, file.filename or "upload.csv", label,
                                                  is_sample, settings.snapshots_dir)
        except (ValueError, UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise HTTPException(400, f"Could not read file: {exc}")
        if rep.errors:
            return JSONResponse({"accepted": 0, "errors": rep.errors, "warnings": rep.warnings}, 422)
        return {"accepted": rep.accepted, "snapshot_id": rep.snapshot_id, "warnings": rep.warnings}

    @app.post("/api/reference/snapshots/{snapshot_id}/active")
    def snapshot_active(snapshot_id: int, active: bool):
        try:
            reference_data.set_snapshot_active(db, snapshot_id, active)
        except KeyError:
            raise HTTPException(404, "Snapshot not found")
        return {"ok": True}

    # ---- evidence -----------------------------------------------------------------------
    @app.post("/api/evidence/preview")
    def evidence_preview(body: SearchIn):
        return evidence_client().preview_request(body.query).__dict__

    @app.post("/api/evidence/search")
    def evidence_search(body: SearchIn):
        try:
            return evidence_client().search(body.query, confirmed=body.confirmed, refresh=body.refresh)
        except ExternalSearchBlocked as exc:
            raise HTTPException(403, str(exc))
        except EvidenceError as exc:
            raise HTTPException(502, str(exc))

    @app.get("/api/evidence")
    def evidence_list():
        with db.session() as s:
            rows = s.scalars(select(EvidenceItem).order_by(EvidenceItem.id.desc()).limit(200)).all()
            return [dict(query=r.query, provider=r.provider, title=r.title, url=r.url, snippet=r.snippet,
                         domain=r.domain, official=r.official, retrieved_at=r.retrieved_at.isoformat(),
                         stale=is_stale(r.retrieved_at.isoformat(), settings.stale_after_days))
                    for r in rows]

    # ---- retrosynthesis -----------------------------------------------------------------
    @app.post("/api/retro/jobs")
    def retro_start(body: RetroIn):
        rec = chem.validate_smiles(body.smiles)
        if not rec.valid:
            try:
                resolved_smiles, _ = name_resolver.resolve_name(body.smiles, settings.opsin_jar)
            except name_resolver.NameResolutionError as exc:
                raise HTTPException(422, f"Invalid structure; offline chemical-name conversion failed: {exc}")
            except name_resolver.NameResolverUnavailable as exc:
                raise HTTPException(422, f"Invalid structure: {rec.error}. {exc}")
            rec = chem.validate_smiles(resolved_smiles)
            if not rec.valid:
                raise HTTPException(502, f"Local name converter returned an invalid SMILES: {rec.error}")
        starter_inchikeys = None
        if body.starter_smiles is not None:
            if not body.starter_smiles:
                raise HTTPException(422, "Enter at least one starting material SMILES.")
            starter_inchikeys = []
            seen_starters = set()
            for index, smiles in enumerate(body.starter_smiles, start=1):
                if len(smiles) > chem.MAX_INPUT_LEN:
                    raise HTTPException(422, f"Starting material {index} exceeds the 5000-character limit.")
                starter = chem.validate_smiles(smiles)
                if not starter.valid:
                    raise HTTPException(422, f"Starting material {index} is invalid: {starter.error}")
                if not starter.inchikey:
                    raise HTTPException(422, f"Starting material {index} could not be assigned an InChIKey.")
                if starter.inchikey not in seen_starters:
                    starter_inchikeys.append(starter.inchikey)
                    seen_starters.add(starter.inchikey)
        if body.project_id is not None:
            with db.session() as s:
                if s.get(Project, body.project_id) is None:
                    raise HTTPException(404, "Project not found.")
        limits = {k: v for k, v in body.model_dump().items() if k != "smiles" and v is not None}
        limits.pop("starter_smiles", None)
        limits.pop("project_id", None)
        try:
            job_id = jobs.start(rec.canonical_smiles, limits, starter_inchikeys=starter_inchikeys,
                                project_id=body.project_id)
        except RuntimeError as exc:
            raise HTTPException(503, str(exc))
        except ValueError as exc:
            raise HTTPException(422, str(exc))
        return {"job_id": job_id, "note": retro.SCORE_NOTE}

    @app.get("/api/retro/jobs/{job_id}")
    def retro_get(job_id: int):
        try:
            return jobs.result(job_id)
        except KeyError:
            raise HTTPException(404, "Job not found")

    @app.post("/api/retro/jobs/{job_id}/cancel")
    def retro_cancel(job_id: int):
        return {"cancelled": jobs.cancel(job_id)}

    def route_screen_data(job_id: int) -> dict:
        try:
            info = jobs.result(job_id)
        except KeyError:
            raise HTTPException(404, "Job not found")
        if info["status"] != "done" or "result" not in info:
            raise HTTPException(409, "Route screening requires a completed job with real engine output")
        rows = info["result"].get("rows")
        if not isinstance(rows, list) or not rows:
            raise HTTPException(422, "Engine output contains no result rows to screen")
        raw_molecules = retro.route_molecules(rows)
        target = chem.validate_smiles(info["target"])
        if not target.valid:
            raise HTTPException(502, "Stored engine job target is not a valid structure")

        compounds: dict[str, dict] = {
            target.inchikey: {
                "smiles": target.canonical_smiles,
                "locations": [{"row": None, "route": None, "path": []}],
            }
        }
        for molecule in raw_molecules:
            record = chem.validate_smiles(molecule["smiles"])
            if not record.valid:
                raise HTTPException(502, f"Engine output contains an invalid molecule: {record.error}")
            item = compounds.setdefault(record.inchikey, {
                "smiles": record.canonical_smiles, "locations": [],
            })
            item["locations"].extend(molecule["locations"])
        with db.session() as s:
            screened = []
            for molecule in compounds.values():
                item = _screen_one(s, molecule["smiles"])
                item["locations"] = molecule["locations"]
                screened.append(item)
        config = info.get("config", {})
        return {
            "job_id": job_id,
            "target": target.canonical_smiles,
            "config": config,
            "engine_version": config.get("engine_version"),
            "rows": rows,
            "compounds": screened,
            "overall": reports.overall_label(screened),
            "route_note": retro.SCORE_NOTE,
            "omissions": ["Reagents/solvents not listed by the engine output were not screened."],
        }

    @app.get("/api/retro/jobs/{job_id}/screen")
    def retro_screen_route(job_id: int):
        return route_screen_data(job_id)

    @app.get("/api/retro/jobs/{job_id}/report")
    def retro_report(job_id: int, format: str = "html"):
        import datetime as dt
        data = route_screen_data(job_id)
        if format == "json":
            return {
                "report_type": "retrosynthesis",
                "generated_at": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                "disclaimer": DISCLAIMER,
                "target": data["target"],
                "search": {
                    "job_id": data["job_id"], "engine": "AiZynthFinder",
                    "engine_version": data["engine_version"], "config": data["config"],
                    "rows": data["rows"],
                },
                "screening": {"overall": data["overall"], "compounds": data["compounds"]},
                "data_versions": reports.dataset_versions(data["compounds"]),
                "software_versions": reports.software_versions(),
                "research_evidence_included": False,
                "limitations": data["omissions"] + [
                    "External research evidence is not linked to this search report.",
                    data["route_note"],
                ],
            }
        if format == "html":
            generated_at = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            return HTMLResponse(reports.build_html(
                compounds=data["compounds"], overall=data["overall"], generated_at=generated_at,
                route={key: data[key] for key in ("target", "config", "rows")},
                route_note=data["route_note"], omissions=data["omissions"],
            ))
        if format == "csv":
            return PlainTextResponse(reports.build_route_csv(
                data["compounds"], {key: data[key] for key in ("target", "config", "engine_version", "rows")}),
                media_type="text/csv")
        raise HTTPException(400, "format must be html, json, or csv")

    @app.get("/api/retro/jobs/{job_id}/log", response_class=PlainTextResponse)
    def retro_log(job_id: int):
        with db.session() as s:
            j = s.get(Job, job_id)
            if j is None or not j.log_path or not Path(j.log_path).is_file():
                raise HTTPException(404, "No log")
            return Path(j.log_path).read_text(errors="replace")[-20000:]

    # ---- reports ------------------------------------------------------------------------
    @app.post("/api/report")
    def report(compounds: list[ScreenIn], format: str = "html"):
        import datetime as dt
        with db.session() as s:
            items = [_screen_one(s, c.smiles, c.name, c.cas, c.source_identifier) for c in compounds]
        now = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        overall = reports.overall_label(items)
        if format == "json":
            return {
                "report_type": "screening",
                "generated_at": now,
                "disclaimer": DISCLAIMER,
                "overall": overall,
                "compounds": items,
                "data_versions": reports.dataset_versions(items),
                "software_versions": reports.software_versions(),
                "research_evidence_included": False,
                "limitations": [
                    "External research evidence is not linked to this screening report.",
                    "No match is not a safety determination or regulatory clearance.",
                ],
            }
        if format == "csv":
            return PlainTextResponse(reports.build_csv(items), media_type="text/csv")
        if format == "html":
            return HTMLResponse(reports.build_html(compounds=items, overall=overall, generated_at=now))
        raise HTTPException(400, "format must be html, json, or csv (PDF uses browser print)")

    # ---- settings / privacy -------------------------------------------------------------
    @app.get("/api/settings")
    def get_settings_api():
        return {"local_only": settings.local_only, "external_search_enabled": settings.external_search_enabled,
                "api_key_configured": bool(get_api_key()), "search_provider": settings.search_provider}

    @app.post("/api/settings/api-key")
    def set_search_api_key(body: ApiKeyIn):
        import keyring
        try:
            keyring.set_password("retrosynth", "search_api_key", body.api_key)
        except keyring.errors.KeyringError as exc:
            raise HTTPException(503, "OS keyring is unavailable; configure RETROSYNTH_SEARCH_API_KEY instead.") from exc
        db.audit("search_api_key_configured", {"storage": "os_keyring"})
        return {"api_key_configured": True}

    @app.post("/api/settings")
    def set_settings(body: SettingsIn):
        changes = {k: v for k, v in body.model_dump().items() if v is not None}
        for k, v in changes.items():
            setattr(settings, k, v)
            with db.session() as s:
                s.merge(Setting(key=k, value="true" if v else "false"))
        if changes:
            db.audit("settings_changed", changes)
        return get_settings_api()

    @app.get("/api/audit")
    def audit():
        with db.session() as s:
            return [dict(at=a.at.isoformat(), action=a.action, detail=json.loads(a.detail_json))
                    for a in s.scalars(select(AuditLog).order_by(AuditLog.id.desc()).limit(200))]

    @app.delete("/api/cache")
    def clear_cache():
        with db.session() as s:
            for row in s.scalars(select(Setting).where(Setting.key.like("evcache:%"))).all():
                s.delete(row)
        db.audit("cache_cleared", {})
        return {"ok": True}

    # static UI, if built
    ui = Path(__file__).resolve().parents[2] / "frontend" / "dist"
    if ui.is_dir():
        from fastapi.staticfiles import StaticFiles
        app.mount("/", StaticFiles(directory=ui, html=True), name="ui")
    return app


def hardware_info() -> dict:
    info = {"platform": platform.platform(), "python": platform.python_version(), "gpu": None}
    smi = shutil.which("nvidia-smi")
    if smi:
        try:
            out = subprocess.run([smi, "--query-gpu=name,memory.total,driver_version", "--format=csv,noheader"],
                                 capture_output=True, text=True, timeout=5)
            info["gpu"] = out.stdout.strip() or None
        except Exception:
            pass
    return info
