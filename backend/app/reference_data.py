"""Import, validate, snapshot and roll back source-attributed reference data."""
from __future__ import annotations

import csv
import hashlib
import io
import json
import re
import shutil
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import urlparse

from sqlalchemy import select

from .db import Database, ReferenceRecord, ReferenceSnapshot
from .screening import CATEGORIES, valid_cas

REQUIRED = ["category", "classification", "source", "source_url", "retrieval_date",
            "jurisdiction", "evidence_quality"]
IDENTIFIERS = ["inchikey", "cas", "source_identifier", "name"]
OPTIONAL = ["aliases", "publication_date", "notes"]
MAX_BYTES = 50 * 1024 * 1024

_SAMPLE_MARKERS = (
    "sample test data",
    "sample test classification",
    "qa synthetic sample",
    "not a real regulatory entry",
    "not a real source",
    "fabricated test row",
    "fabricated conflicting test row",
)


@dataclass
class ImportReport:
    accepted: int = 0
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    snapshot_id: int | None = None


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def _validate_row(i: int, row: dict, rep: ImportReport) -> bool:
    missing = [c for c in REQUIRED if not (row.get(c) or "").strip()]
    if missing:
        rep.errors.append(f"row {i}: missing required fields {missing}")
        return False
    if not any((row.get(c) or "").strip() for c in IDENTIFIERS):
        rep.errors.append(f"row {i}: needs at least one identifier ({IDENTIFIERS})")
        return False
    if row["category"] not in CATEGORIES:
        rep.errors.append(f"row {i}: unknown category {row['category']!r}")
        return False
    try:
        parsed_url = urlparse(row["source_url"].strip())
        port = parsed_url.port
        valid_url = (parsed_url.scheme in {"http", "https"} and bool(parsed_url.hostname) and
                     parsed_url.username is None and parsed_url.password is None and
                     not any(char.isspace() for char in parsed_url.netloc) and
                     (port is None or 1 <= port <= 65535))
    except ValueError:
        valid_url = False
    if not valid_url:
        rep.errors.append(f"row {i}: source_url must be an absolute http(s) URL without credentials")
        return False
    cas = (row.get("cas") or "").strip()
    if cas and not valid_cas(cas):
        rep.errors.append(f"row {i}: invalid CAS number {cas!r}")
        return False
    ik = (row.get("inchikey") or "").strip()
    if ik and not re.fullmatch(r"[A-Z]{14}-[A-Z]{10}-[A-Z]", ik.upper()):
        rep.errors.append(f"row {i}: malformed InChIKey {ik!r}")
        return False
    return True


def parse_rows(data: bytes, filename: str) -> list[dict]:
    if len(data) > MAX_BYTES:
        raise ValueError("file too large")
    text = data.decode("utf-8-sig")
    if filename.lower().endswith(".json"):
        rows = json.loads(text)
        if not isinstance(rows, list):
            raise ValueError("JSON must be a list of objects")
        if any(not isinstance(row, dict) for row in rows):
            raise ValueError("JSON must be a list of objects")
        return [{k: ("" if v is None else (json.dumps(v) if isinstance(v, list) else str(v)))
                 for k, v in r.items()} for r in rows]
    return list(csv.DictReader(io.StringIO(text)))


def _contains_synthetic_markers(rows: list[dict]) -> bool:
    for row in rows:
        if (row.get("evidence_quality") or "").strip().casefold() == "sample":
            return True
        if any(marker in str(value).casefold() for value in row.values() if value
               for marker in _SAMPLE_MARKERS):
            return True
        try:
            hostname = (urlparse((row.get("source_url") or "").strip()).hostname or "").casefold()
        except ValueError:
            hostname = ""
        if hostname == "invalid" or hostname.endswith(".invalid"):
            return True
    return False


def import_reference(db: Database, data: bytes, filename: str, label: str,
                     is_sample: bool = False, snapshots_dir: Path | None = None) -> ImportReport:
    rep = ImportReport()
    rows = parse_rows(data, filename)
    synthetic_markers = _contains_synthetic_markers(rows)
    if synthetic_markers and not is_sample:
        is_sample = True
        rep.warnings.append(
            "Synthetic/test-data markers detected; this snapshot is labeled SAMPLE and is not regulatory evidence."
        )
    good: list[dict] = []
    seen: set[tuple] = set()
    for i, row in enumerate(rows, start=2):  # row 1 is the CSV header
        if not _validate_row(i, row, rep):
            continue
        key = (row.get("inchikey"), row.get("cas"), row.get("source_identifier"),
               row["category"], row["source"])
        if key in seen:
            rep.warnings.append(f"row {i}: duplicate record skipped")
            continue
        seen.add(key)
        good.append(row)
    if rep.errors:
        # All-or-nothing: never partially import provenance-incomplete data.
        return rep
    digest = sha256_bytes(data)
    if snapshots_dir:
        snapshots_dir.mkdir(parents=True, exist_ok=True)
        (snapshots_dir / f"{digest[:16]}-{Path(filename).name}").write_bytes(data)
    with db.session() as s:
        snap = ReferenceSnapshot(label=label, source_file=Path(filename).name, sha256=digest,
                                 is_sample=is_sample, record_count=len(good))
        s.add(snap)
        s.flush()
        for r in good:
            aliases = r.get("aliases") or ""
            if aliases and not aliases.startswith("["):
                aliases = json.dumps([a.strip() for a in aliases.split("|") if a.strip()])
            s.add(ReferenceRecord(
                snapshot_id=snap.id, inchikey=(r.get("inchikey") or None), cas=(r.get("cas") or None),
                source_identifier=(r.get("source_identifier") or None), name=(r.get("name") or None),
                aliases=aliases or None, category=r["category"], classification=r["classification"],
                source=r["source"], source_url=r["source_url"],
                publication_date=(r.get("publication_date") or None), retrieval_date=r["retrieval_date"],
                jurisdiction=r["jurisdiction"], evidence_quality=r["evidence_quality"],
                notes=(r.get("notes") or None)))
        rep.snapshot_id = snap.id
    rep.accepted = len(good)
    db.audit("reference_import", {"snapshot": rep.snapshot_id, "label": label, "sha256": digest,
                                  "records": len(good), "sample": is_sample})
    return rep


def set_snapshot_active(db: Database, snapshot_id: int, active: bool) -> None:
    """Rollback/restore = deactivate/activate a snapshot. Data is never destroyed."""
    with db.session() as s:
        snap = s.get(ReferenceSnapshot, snapshot_id)
        if snap is None:
            raise KeyError(f"snapshot {snapshot_id} not found")
        snap.active = active
    db.audit("snapshot_active", {"snapshot": snapshot_id, "active": active})


def list_snapshots(db: Database) -> list[dict]:
    with db.session() as s:
        return [dict(id=x.id, label=x.label, source_file=x.source_file, sha256=x.sha256,
                     is_sample=x.is_sample, active=x.active, record_count=x.record_count,
                     imported_at=x.imported_at.isoformat())
                for x in s.scalars(select(ReferenceSnapshot).order_by(ReferenceSnapshot.id))]
