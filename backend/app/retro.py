"""AiZynthFinder backend adapter.

Never fabricates routes: if the engine, config, models or stock are missing, diagnostics say so
and run_job refuses to start. Routes come only from real `aizynthcli` output.
Route scores here are model/heuristic-derived (neural policy + stock availability), not
experimentally validated confidence.
"""
from __future__ import annotations

import gzip
import json
import os
import re
import shutil
import signal
import subprocess
import threading
from dataclasses import dataclass, asdict
from pathlib import Path

import yaml
from sqlalchemy import select

from .config import Settings
from .db import Database, Job, Project, utcnow

SCORE_NOTE = ("Route scores are computed by the engine from neural-network policy probabilities and "
              "stock availability. They are model-derived heuristics, not measured yields or "
              "experimental confidence. Routes require expert validation.")

LIMITS = {"iteration_limit": (1, 5000), "time_limit": (5, 3600), "max_transforms": (1, 12)}
PATH_KEYS = {"model", "policy_model", "template", "templates", "path"}
PATH_SUFFIXES = (".onnx", ".csv", ".csv.gz", ".hdf5", ".h5")


@dataclass
class Diagnostics:
    engine_installed: bool
    engine_path: str | None
    engine_version: str | None
    config_path: str
    config_found: bool
    files_missing: list[str]
    ready: bool
    messages: list[str]

    def to_dict(self) -> dict:
        return asdict(self)


def _engine_version() -> str | None:
    try:
        from importlib.metadata import version
        return version("aizynthfinder")
    except Exception:
        return None


def _referenced_paths(cfg: dict) -> list[str]:
    paths: list[str] = []

    def is_path_reference(value: str, key: str, section: str) -> bool:
        if key == "type":
            return False
        return key in PATH_KEYS or (section == "stock" and key == "path") \
            or value.lower().endswith(PATH_SUFFIXES)

    def walk(node, key="", section=""):
        if isinstance(node, dict):
            for k, v in node.items():
                walk(v, k, section)
        elif isinstance(node, list):
            for v in node:
                walk(v, key, section)
        elif isinstance(node, str):
            if is_path_reference(node, key, section):
                paths.append(node)

    for section in ("expansion", "filter", "stock"):
        if section in cfg:
            walk(cfg[section], section=section)
    return paths


def diagnostics(settings: Settings) -> Diagnostics:
    exe = shutil.which("aizynthcli")
    cfg_path = settings.aizynth_config
    msgs: list[str] = []
    missing: list[str] = []
    if not exe:
        msgs.append("aizynthcli not found on PATH. Install AiZynthFinder in the app environment "
                    "(see docs/INSTALL.md). Python 3.10-3.12 is required.")
    cfg = None
    if not cfg_path.is_file():
        msgs.append(f"AiZynthFinder config not found at {cfg_path}. Run scripts/download_models.sh "
                    "(uses the official `download_public_data` command).")
    else:
        try:
            cfg = yaml.safe_load(cfg_path.read_text()) or {}
        except yaml.YAMLError as exc:
            msgs.append(f"Config is not valid YAML: {exc}")
    if cfg is not None:
        for p in _referenced_paths(cfg):
            pp = Path(p)
            if not pp.is_absolute():
                pp = cfg_path.parent / pp
            if not pp.exists():
                missing.append(str(pp))
        if missing:
            msgs.append(f"{len(missing)} model/stock file(s) referenced by the config are missing.")
        if not cfg.get("expansion"):
            msgs.append("Config has no 'expansion' policy.")
        if not cfg.get("stock"):
            msgs.append("Config has no 'stock' section - searches cannot be marked solved.")
    ready = bool(exe) and cfg is not None and not missing and bool(cfg and cfg.get("expansion")) \
        and bool(cfg and cfg.get("stock"))
    if ready:
        msgs.append("Backend files present. This checks files only; run a test search to confirm "
                    "the models load.")
    return Diagnostics(bool(exe), exe, _engine_version(), str(cfg_path), cfg_path.is_file(),
                       missing, ready, msgs)


def clamp_limits(requested: dict) -> dict:
    out = {}
    for key, (lo, hi) in LIMITS.items():
        if key in requested and requested[key] is not None:
            v = int(requested[key])
            if not lo <= v <= hi:
                raise ValueError(f"{key} must be between {lo} and {hi}")
            out[key] = v
    return out


def build_job_config(settings: Settings, limits: dict, job_dir: Path,
                     starter_inchikeys: list[str] | None = None) -> Path:
    """Copy the user's config and override only the search limits. Original is untouched."""
    cfg = yaml.safe_load(settings.aizynth_config.read_text()) or {}
    base = settings.aizynth_config.parent
    # make relative model paths absolute so the copy works from the job directory
    def absolutize(node, key="", section=""):
        if isinstance(node, dict):
            return {k: absolutize(v, k, section) for k, v in node.items()}
        if isinstance(node, list):
            return [absolutize(v, key, section) for v in node]
        if isinstance(node, str) and (key in PATH_KEYS or section == "stock"
                                      or node.lower().endswith(PATH_SUFFIXES)) \
                and not os.path.isabs(node):
            return str((base / node).resolve())
        return node
    for section in ("expansion", "filter", "stock"):
        if section in cfg:
            cfg[section] = absolutize(cfg[section], section=section)
    if starter_inchikeys is not None:
        stock_path = job_dir / "starter_inchikeys.txt"
        stock_path.write_text("\n".join(starter_inchikeys) + "\n")
        stock_path.chmod(0o600)
        previous_stock = cfg.get("stock", {})
        stock = {"user_starters": {"type": "inchiset", "path": str(stock_path)}}
        if isinstance(previous_stock, dict) and "stop_criteria" in previous_stock:
            stock["stop_criteria"] = previous_stock["stop_criteria"]
        cfg["stock"] = stock
    cfg.setdefault("search", {}).update(limits)
    out = job_dir / "config.yml"
    # AiZynthFinder's CLI defaults to the first configured expansion policy.
    out.write_text(yaml.safe_dump(cfg, sort_keys=False))
    return out


def _configured_stocks(config_path: Path) -> list[str]:
    cfg = yaml.safe_load(config_path.read_text()) or {}
    stock_config = cfg.get("stock")
    if not isinstance(stock_config, dict):
        return []
    return [name for name in stock_config if name != "stop_criteria"]


def parse_output(path: Path) -> dict:
    """Parse aizynthcli's output.json.gz (pandas 'table' orient) without needing pandas."""
    with gzip.open(path, "rt") as fh:
        table = json.load(fh)
    rows = table.get("data", [])
    return {"rows": rows, "note": SCORE_NOTE}


def route_molecules(rows: list[dict]) -> list[dict]:
    """Extract molecule nodes from parsed engine trees with their route locations."""
    found: dict[str, dict] = {}

    def walk(node, row_index: int, route_index: int, path: tuple[int, ...] = ()):
        if isinstance(node, list):
            for index, child in enumerate(node):
                walk(child, row_index, route_index, path + (index,))
            return
        if not isinstance(node, dict):
            return
        if node.get("type") == "mol" and isinstance(node.get("smiles"), str):
            smiles = node["smiles"]
            entry = found.setdefault(smiles, {"smiles": smiles, "locations": []})
            entry["locations"].append({"row": row_index, "route": route_index,
                                       "path": list(path)})
        children = node.get("children")
        if isinstance(children, (dict, list)):
            walk(children, row_index, route_index, path)

    for row_index, row in enumerate(rows):
        trees = row.get("trees") if isinstance(row, dict) else None
        if isinstance(trees, dict):
            trees = [trees]
        if not isinstance(trees, list):
            continue
        for route_index, tree in enumerate(trees):
            walk(tree, row_index, route_index)
    return list(found.values())


class JobRunner:
    def __init__(self, settings: Settings, db: Database):
        self.settings, self.db = settings, db
        self._procs: dict[int, subprocess.Popen] = {}
        self._lock = threading.Lock()

    def start(self, smiles: str, limits: dict | None = None,
              starter_inchikeys: list[str] | None = None, project_id: int | None = None) -> int:
        if starter_inchikeys is not None:
            if not starter_inchikeys or len(starter_inchikeys) > 250:
                raise ValueError("Provide between 1 and 250 starting materials.")
            if any(not isinstance(key, str) or not re.fullmatch(r"[A-Z]{14}-[A-Z]{10}-[A-Z]", key)
                   for key in starter_inchikeys):
                raise ValueError("Starting materials must be valid InChIKeys.")
            starter_inchikeys = list(dict.fromkeys(starter_inchikeys))
        diag = diagnostics(self.settings)
        if not diag.ready:
            raise RuntimeError("Retrosynthesis backend not ready: " + " ".join(diag.messages))
        stocks = ["user_starters"] if starter_inchikeys is not None \
            else _configured_stocks(self.settings.aizynth_config)
        if not stocks:
            raise RuntimeError("AiZynthFinder config has no selectable stock entries.")
        limits = clamp_limits(limits or {})
        with self.db.session() as s:
            if project_id is not None and s.get(Project, project_id) is None:
                raise ValueError("Project not found.")
            job = Job(kind="retrosynthesis", status="queued", target_smiles=smiles,
                      project_id=project_id,
                      config_json=json.dumps({"limits": limits, "engine_version": diag.engine_version}))
            s.add(job)
            s.flush()
            job_id = job.id
        job_dir = self.settings.jobs_dir / str(job_id)
        log = job_dir / "job.log"
        out = job_dir / "output.json.gz"
        logf = None
        try:
            job_dir.mkdir(parents=True, exist_ok=True)
            (job_dir / "target.smi").write_text(smiles.strip() + "\n")
            cfg = build_job_config(self.settings, limits, job_dir, starter_inchikeys)
            cmd = [diag.engine_path, "--config", str(cfg), "--smiles", str(job_dir / "target.smi"),
                   "--stocks", *stocks, "--output", str(out), "--nproc", "1"]  # argument array, no shell
            logf = open(log, "wb")
            proc = subprocess.Popen(cmd, stdout=logf, stderr=subprocess.STDOUT, cwd=job_dir,
                                    start_new_session=True)
        except OSError as exc:
            if logf is not None:
                logf.close()
            message = f"Could not prepare or start AiZynthFinder job: {exc}"
            with self.db.session() as s:
                job = s.get(Job, job_id)
                job.status, job.error, job.finished_at = "failed", message, utcnow()
                job.log_path = str(log) if log.is_file() else None
            raise RuntimeError(message) from exc
        with self._lock:
            self._procs[job_id] = proc
        with self.db.session() as s:
            j = s.get(Job, job_id)
            j.status, j.pid, j.log_path, j.output_path = "running", proc.pid, str(log), str(out)
        timeout = int(limits.get("time_limit", 120)) * 3 + 120  # hard wall-clock backstop
        threading.Thread(target=self._watch, args=(job_id, proc, logf, out, timeout), daemon=True).start()
        return job_id

    def _watch(self, job_id, proc, logf, out, timeout):
        status, error = "done", None
        try:
            proc.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            self._kill(proc)
            status, error = "failed", f"Timed out after {timeout}s"
        finally:
            logf.close()
        with self._lock:
            self._procs.pop(job_id, None)
        with self.db.session() as s:
            j = s.get(Job, job_id)
            if j.status == "cancelled":
                return
            if status == "done" and proc.returncode != 0:
                status, error = "failed", f"aizynthcli exited with code {proc.returncode}; see job log"
            elif status == "done" and not Path(out).is_file():
                status, error = "failed", "Engine finished but wrote no output file"
            j.status, j.error, j.finished_at = status, error, utcnow()

    @staticmethod
    def _kill(proc):
        try:
            os.killpg(proc.pid, signal.SIGTERM)
            try:
                proc.wait(5)
            except subprocess.TimeoutExpired:
                os.killpg(proc.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass

    def cancel(self, job_id: int) -> bool:
        with self.db.session() as s:
            j = s.get(Job, job_id)
            if j is None or j.status not in ("queued", "running"):
                return False
            j.status, j.finished_at = "cancelled", utcnow()
        with self._lock:
            proc = self._procs.get(job_id)
        if proc:
            self._kill(proc)
        return True

    def result(self, job_id: int) -> dict:
        with self.db.session() as s:
            j = s.get(Job, job_id)
            if j is None:
                raise KeyError(job_id)
            info = dict(id=j.id, status=j.status, target=j.target_smiles, error=j.error,
                        config=json.loads(j.config_json))
            out = j.output_path
        if info["status"] == "done" and out and Path(out).is_file():
            info["result"] = parse_output(Path(out))
        return info
