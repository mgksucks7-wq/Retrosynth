import asyncio
import csv
import json

import httpx
import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from backend.app import name_resolver, reports, retro
from backend.app.db import Compound, Job
from backend.app.evidence import (BRAVE_URL, EvidenceClient, EvidenceError, ExternalSearchBlocked,
                                  is_official)
from backend.app.main import MAX_UPLOAD_BYTES, _read_upload_limited, create_app
from conftest import SAMPLE, authenticated_test_client


def brave_payload():
    return {"web": {"results": [
        {"title": "eCFR 21 CFR 1308", "url": "https://www.ecfr.gov/current/title-21/part-1308",
         "description": "Schedules of controlled substances"},
        {"title": "Some blog", "url": "https://ecfr.gov.evil.example/x", "description": "lookalike"},
        {"title": "bad", "url": "javascript:alert(1)", "description": "x"},
    ]}}


def make_client(settings, db, handler, key="k", local_only=False, enabled=True):
    settings.local_only, settings.external_search_enabled = local_only, enabled
    settings.search_min_interval_s = 0
    return EvidenceClient(settings, db, key, transport=httpx.MockTransport(handler))


def test_upload_reader_caps_bytes_before_reading_the_entire_file():
    class OversizedUpload:
        requested_size = None

        async def read(self, size):
            self.requested_size = size
            return b"x" * size

    upload = OversizedUpload()
    with pytest.raises(HTTPException) as error:
        asyncio.run(_read_upload_limited(upload))

    assert error.value.status_code == 413
    assert upload.requested_size == MAX_UPLOAD_BYTES + 1


# ---- evidence ------------------------------------------------------------------------
def test_official_allowlist_is_by_domain_not_lookalike():
    assert is_official("https://www.ecfr.gov/x")
    assert is_official("https://pubchem.ncbi.nlm.nih.gov/compound/1")
    assert not is_official("https://ecfr.gov.evil.example/x")
    assert not is_official("https://notecfr.gov/x")
    assert not is_official("not a url")


def test_search_records_url_timestamp_provider(settings, db):
    seen = []

    def handler(req):
        seen.append(req)
        return httpx.Response(200, json=brave_payload())
    c = make_client(settings, db, handler)
    out = c.search("ethanol regulatory status", confirmed=True)
    assert len(seen) == 1 and str(seen[0].url).startswith(BRAVE_URL)
    assert seen[0].headers["X-Subscription-Token"] == "k"
    assert [i["official"] for i in out["items"]] == [True, False]  # js: url dropped
    assert all(i["provider"] == "brave" and i["retrieved_at"] and i["url"].startswith("https://")
               for i in out["items"])
    assert "leads" in out["note"]


def test_cache_prevents_second_request(settings, db):
    n = []
    c = make_client(settings, db, lambda r: (n.append(1), httpx.Response(200, json=brave_payload()))[1])
    c.search("q1", confirmed=True)
    again = c.search("q1", confirmed=True)
    assert again["from_cache"] and len(n) == 1
    c.search("q1", confirmed=True, refresh=True)
    assert len(n) == 2


def test_local_only_makes_no_request(settings, db):
    def boom(req):
        raise AssertionError("network used in local-only mode")
    c = make_client(settings, db, boom, local_only=True)
    with pytest.raises(ExternalSearchBlocked):
        c.search("ethanol", confirmed=True)


def test_disabled_and_unconfirmed_make_no_request(settings, db):
    def boom(req):
        raise AssertionError("network used")
    with pytest.raises(ExternalSearchBlocked):
        make_client(settings, db, boom, enabled=False).search("ethanol", confirmed=True)
    with pytest.raises(ExternalSearchBlocked) as e:
        make_client(settings, db, boom).search("ethanol", confirmed=False)
    assert "ethanol" in str(e.value)  # shows exactly what would be sent


@pytest.mark.parametrize("resp,msg", [
    (httpx.Response(429), "Rate limited"), (httpx.Response(401), "API key"),
    (httpx.Response(500), "HTTP 500"), (httpx.Response(200, content=b"not json"), "invalid JSON")])
def test_provider_errors_handled(settings, db, resp, msg):
    c = make_client(settings, db, lambda r: resp)
    with pytest.raises(EvidenceError, match=msg):
        c.search("x1", confirmed=True)


def test_timeout_and_missing_key(settings, db):
    def slow(req):
        raise httpx.ReadTimeout("t")
    with pytest.raises(EvidenceError, match="timed out"):
        make_client(settings, db, slow).search("x1", confirmed=True)
    with pytest.raises(EvidenceError, match="API key"):
        make_client(settings, db, slow, key=None).search("x1", confirmed=True)


# ---- API -----------------------------------------------------------------------------
@pytest.fixture()
def client(settings, db):
    def boom(req):
        raise AssertionError("unexpected network")
    return authenticated_test_client(create_app(settings, db, evidence_transport=httpx.MockTransport(boom)))


def test_defaults_are_private(client):
    st = client.get("/api/status").json()
    assert st["local_only"] is True and st["external_search_enabled"] is False
    assert st["reference_records"] == 0 and st["warnings"]
    assert client.post("/api/evidence/search", json={"query": "ethanol", "confirmed": True}).status_code == 403


def test_foreign_host_and_origin_rejected(client):
    assert client.get("/api/status", headers={"host": "evil.example"}).status_code == 403
    assert client.get("/api/status", headers={"host": "[evil.example]"}).status_code == 403
    assert client.get("/api/status", headers={"host": "[::1]"}).status_code == 200
    r = client.post("/api/molecule/validate", json={"smiles": "CCO"}, headers={"origin": "https://evil.example"})
    assert r.status_code == 403
    malformed = client.post("/api/molecule/validate", json={"smiles": "CCO"}, headers={"origin": "https://[evil"})
    assert malformed.status_code == 403


def test_validate_endpoint_and_save(client):
    ok = client.post("/api/molecule/validate", json={"smiles": "CCO", "save": True}).json()
    assert ok["valid"] and ok["compound_id"] and "<svg" in ok["svg"]
    bad = client.post("/api/molecule/validate", json={"smiles": "C(C"}).json()
    assert bad["valid"] is False and bad["error"]


def test_project_molecule_lifecycle_preserves_records_when_project_deleted(client, db):
    created = client.post("/api/projects", json={"name": "  Benign examples  "})
    assert created.status_code == 200
    project = created.json()
    assert project["name"] == "Benign examples"
    assert client.post("/api/projects", json={"name": "Benign examples"}).status_code == 409
    assert client.post("/api/projects", json={"name": "   "}).status_code == 422
    assert client.get("/api/projects").json()[0]["compound_count"] == 0
    with db.session() as session:
        job = Job(
            project_id=project["id"], kind="retrosynthesis", status="done",
            target_smiles="CCO", config_json="{}",
        )
        session.add(job)
        session.flush()
        job_id = job.id
    assert client.post("/api/molecule/validate", json={
        "smiles": "CCO", "project_id": project["id"],
    }).status_code == 422
    assert client.post("/api/molecule/validate", json={
        "smiles": "CCO", "save": True, "project_id": project["id"] + 1000,
    }).status_code == 404

    saved = client.post("/api/molecule/validate", json={
        "smiles": "CCO", "name": "ethanol", "save": True, "project_id": project["id"],
    })
    assert saved.status_code == 200
    project_detail = client.get(f"/api/projects/{project['id']}").json()
    assert len(project_detail["compounds"]) == 1
    assert project_detail["compounds"][0]["formula"] == "C2H6O"
    assert project_detail["jobs"][0]["target"] == "CCO"
    project_summary = client.get("/api/projects").json()[0]
    assert project_summary["compound_count"] == 1 and project_summary["job_count"] == 1

    deleted = client.delete(f"/api/projects/{project['id']}")
    assert deleted.json() == {"ok": True, "preserved_compounds": 1, "preserved_jobs": 1}
    assert any(a["action"] == "project_deleted" for a in client.get("/api/audit").json())
    assert client.get(f"/api/projects/{project['id']}").status_code == 404
    with db.session() as session:
        compound = session.get(Compound, saved.json()["compound_id"])
        assert compound is not None and compound.project_id is None
        job = session.get(Job, job_id)
        assert job is not None and job.project_id is None


def test_project_json_round_trip_imports_molecules_but_not_search_jobs(client):
    original = client.post("/api/projects", json={"name": "Original project"}).json()
    saved = client.post("/api/molecule/validate", json={
        "smiles": "CCO", "name": "ethanol", "save": True, "project_id": original["id"],
    })
    assert saved.status_code == 200
    exported = client.get(f"/api/projects/{original['id']}").json()
    exported["name"] = "Imported project"
    exported["jobs"] = [{"id": 99, "status": "done", "target": "CCO"}]
    upload = {"file": ("project.json", json.dumps(exported), "application/json")}

    imported = client.post("/api/projects/import", files=upload)

    assert imported.status_code == 200
    result = imported.json()
    assert result["imported_compounds"] == 1
    assert result["search_history_not_restored"] == 1
    project = client.get(f"/api/projects/{result['id']}").json()
    assert project["name"] == "Imported project"
    assert len(project["compounds"]) == 1
    assert project["compounds"][0]["smiles"] == "CCO"
    assert project["jobs"] == []
    assert any(a["action"] == "project_imported" for a in client.get("/api/audit").json())


def test_project_import_rejects_duplicates_and_invalid_structures_atomically(client):
    assert client.post("/api/projects", json={"name": "Existing"}).status_code == 200
    duplicate_name = {"file": ("project.json", json.dumps({
        "name": "Existing", "compounds": [{"smiles": "CCO"}],
    }), "application/json")}
    assert client.post("/api/projects/import", files=duplicate_name).status_code == 409

    invalid_structure = {"file": ("project.json", json.dumps({
        "name": "Must not be created",
        "compounds": [{"smiles": "CCO"}, {"smiles": "C(C"}],
    }), "application/json")}
    assert client.post("/api/projects/import", files=invalid_structure).status_code == 422
    assert [item["name"] for item in client.get("/api/projects").json()] == ["Existing"]
    malformed_json = {"file": ("project.json", b"\xff", "application/json")}
    assert client.post("/api/projects/import", files=malformed_json).status_code == 400


def test_retro_search_can_be_associated_with_project(client, monkeypatch):
    project = client.post("/api/projects", json={"name": "Search history"}).json()
    seen = {}

    def fake_start(runner, smiles, limits=None, starter_inchikeys=None, project_id=None):
        seen.update(smiles=smiles, limits=limits, starter_inchikeys=starter_inchikeys, project_id=project_id)
        return 42

    monkeypatch.setattr(retro.JobRunner, "start", fake_start)
    response = client.post("/api/retro/jobs", json={"smiles": "CCO", "project_id": project["id"]})
    assert response.status_code == 200 and response.json()["job_id"] == 42
    assert seen["smiles"] == "CCO" and seen["project_id"] == project["id"]
    assert "project_id" not in seen["limits"]
    assert client.post("/api/retro/jobs", json={"smiles": "CCO", "project_id": project["id"] + 1000}).status_code == 404


def test_retro_search_resolves_a_plaintext_target_locally(client, monkeypatch):
    seen = {}

    monkeypatch.setattr(name_resolver, "resolve_name", lambda name, jar: ("C(C)O", None))

    def fake_start(runner, smiles, limits=None, starter_inchikeys=None, project_id=None):
        seen["smiles"] = smiles
        return 42

    monkeypatch.setattr(retro.JobRunner, "start", fake_start)
    response = client.post("/api/retro/jobs", json={"smiles": "ethanol"})

    assert response.status_code == 200 and response.json()["job_id"] == 42
    assert seen["smiles"] == "CCO"

    def unsupported(name, jar):
        raise name_resolver.NameResolutionError("unsupported name")

    monkeypatch.setattr(name_resolver, "resolve_name", unsupported)
    invalid = client.post("/api/retro/jobs", json={"smiles": "not a chemical"})
    assert invalid.status_code == 422
    assert "offline chemical-name conversion failed" in invalid.json()["detail"]


def test_local_name_to_smiles_api(client, monkeypatch):
    monkeypatch.setattr(name_resolver, "resolve_name", lambda name, jar: ("C(C)O", None))
    result = client.post("/api/molecule/resolve-name", json={"name": "ethanol"})

    assert result.status_code == 200
    assert result.json() == {"name": "ethanol", "smiles": "CCO", "formula": "C2H6O", "warning": None}

    def unsupported(name, jar):
        raise name_resolver.NameResolutionError("unsupported name")

    monkeypatch.setattr(name_resolver, "resolve_name", unsupported)
    assert client.post("/api/molecule/resolve-name", json={"name": "unknown"}).status_code == 422


def test_screen_flow_via_api(client):
    files = {"file": (SAMPLE.name, SAMPLE.read_bytes(), "text/csv")}
    r = client.post("/api/reference/import", files=files, data={"label": "sample", "is_sample": "true"})
    assert r.status_code == 200 and r.json()["accepted"] == 4
    listed = client.post("/api/screen", json={"smiles": "CC(=O)O"}).json()
    assert listed["screen"]["status"] == "listed"
    assert "not compliant" in listed["overall"].lower()
    none = client.post("/api/screen", json={"smiles": "c1ccccc1"}).json()
    assert none["screen"]["status"] == "no_exact_match"
    assert "not clearance" in none["screen"]["label"].lower()
    assert "not clearance" in none["overall"].lower()
    assert client.post("/api/screen", json={"smiles": "CCO", "cas": "64-17-6"}).status_code == 422
    assert client.post("/api/screen", json={"smiles": "C(C"}).status_code == 422


def test_review_unlocks_only_the_unreviewed_label(client):
    s = client.post("/api/screen", json={"smiles": "c1ccccc1"}).json()
    # no reference data -> UNKNOWN, still not compliant even after review
    assert "not compliant" in s["overall"].lower()
    assert client.post(f"/api/screen/{s['screening_id']}/review", data={"note": "ok"}).status_code == 200


def test_bad_reference_upload_rejected(client):
    r = client.post("/api/reference/import", files={"file": ("x.csv", b"name\nfoo\n", "text/csv")},
                    data={"label": "bad"})
    assert r.status_code == 422 and r.json()["errors"]


def test_settings_change_is_audited_and_persisted(settings, db, client):
    client.post("/api/settings", json={"local_only": False, "external_search_enabled": True})
    audit = client.get("/api/audit").json()
    assert any(a["action"] == "settings_changed" for a in audit)
    s2 = authenticated_test_client(create_app(type(settings)(), db))  # reload from DB
    assert s2.get("/api/settings").json()["external_search_enabled"] is True


def test_api_requires_a_per_launch_token(settings, db):
    client1 = TestClient(create_app(settings, db))
    assert client1.get("/api/status").status_code == 401
    session1 = client1.get("/api/session")
    token1 = session1.json()["token"]
    assert session1.headers["cache-control"] == "no-store"
    client1.headers["Authorization"] = f"Bearer {token1}"
    assert client1.get("/api/status").status_code == 200

    client2 = TestClient(create_app(settings, db))
    token2 = client2.get("/api/session").json()["token"]
    assert token1 != token2
    client2.headers["Authorization"] = f"Bearer {token1}"
    assert client2.get("/api/status").status_code == 401


def test_search_api_key_is_written_to_keyring_without_leaking(settings, db, client, monkeypatch):
    import keyring

    saved = {}
    monkeypatch.setattr(keyring, "set_password", lambda service, user, value: saved.update({user: value}))
    monkeypatch.setattr(keyring, "get_password", lambda service, user: saved.get(user))
    secret = "test-key-not-for-production"

    response = client.post("/api/settings/api-key", json={"api_key": secret})

    assert response.status_code == 200 and response.json() == {"api_key_configured": True}
    assert saved["search_api_key"] == secret
    assert secret not in response.text
    audit = client.get("/api/audit").json()
    assert audit[0]["action"] == "search_api_key_configured"
    assert audit[0]["detail"] == {"storage": "os_keyring"}


def test_keyring_failure_is_explicit_and_does_not_log_key(settings, db, client, monkeypatch):
    import keyring

    secret = "test-key-not-for-production"

    def fail_store(*args):
        raise keyring.errors.KeyringError("unavailable")

    monkeypatch.setattr(keyring, "set_password", fail_store)

    response = client.post("/api/settings/api-key", json={"api_key": secret})

    assert response.status_code == 503
    assert secret not in response.text
    assert client.get("/api/audit").json() == []


def test_retro_refuses_when_backend_missing(client):
    d = client.get("/api/diagnostics/retrosynthesis").json()
    assert d["ready"] is False and d["messages"]
    r = client.post("/api/retro/jobs", json={"smiles": "CCO"})
    assert r.status_code == 503  # no fabricated routes
    assert client.post("/api/retro/jobs", json={"smiles": "C(C"}).status_code == 422


# ---- reports -------------------------------------------------------------------------
def test_reports_reproducible_and_escaped(client):
    client.post("/api/reference/import", files={"file": (SAMPLE.name, SAMPLE.read_bytes(), "text/csv")},
                data={"label": "s", "is_sample": "true"})
    body = [{"smiles": "CC(=O)O", "name": "<script>alert(1)</script>"}, {"smiles": "c1ccccc1"}]
    from backend.app.main import ScreenIn  # noqa
    items = []
    for b in body:
        items.append(client.post("/api/screen", json=b).json())
    kw = dict(compounds=items, overall=reports.overall_label(items), generated_at="2026-01-01T00:00:00Z",
              versions={"retrosynth": "t"})
    a, b = reports.build_html(**kw), reports.build_html(**kw)
    assert a == b and "<script>alert(1)</script>" not in a and "&lt;script&gt;" in a
    assert "Screening result - not legal advice" in a and "No route data included" in a
    assert "@media print" in a
    assert "Validation status" in a and "External research evidence is not linked" in a
    assert "YES - not regulatory" in a and 'href="https://example.invalid/sample"' in a
    assert "sample" in a and "SHA-256" in a
    c1, c2 = reports.build_csv(items), reports.build_csv(items)
    assert c1 == c2 and c1.splitlines()[0].startswith("smiles,canonical_smiles")
    screening_csv = client.post("/api/report?format=csv", json=body)
    assert screening_csv.status_code == 200
    csv_rows = list(csv.DictReader(screening_csv.text.splitlines()))
    assert len(csv_rows) == 2 and all(None not in row for row in csv_rows)
    assert csv_rows[0]["dataset_label"] == "s" and csv_rows[0]["dataset_sha256"]
    json_report = client.post("/api/report?format=json", json=body).json()
    assert json_report["report_type"] == "screening"
    assert json_report["research_evidence_included"] is False
    assert json_report["data_versions"][0]["label"] == "s"
    assert json_report["compounds"][0]["validation_status"] == "valid"
    assert json_report["compounds"][0]["screen"]["matches"][0]["dataset_sha256"]
    assert client.post("/api/report?format=pdf", json=body).status_code == 400
