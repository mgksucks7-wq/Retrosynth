"""Source-attributed hazard/regulatory screening.

Design rules (enforced by tests):
  * Exact InChIKey/CAS/source-id match -> LISTED (structure-level evidence).
  * Name/alias-only match            -> POSSIBLE_MATCH (never LISTED).
  * Several records that disagree    -> CONFLICTING.
  * Empty reference data / no data   -> UNKNOWN (screening could not run meaningfully).
  * Reference data present, no match -> NO_EXACT_MATCH, always labeled "not clearance".
  * Nothing here ever returns safe / legal / unregulated / compliant-passed unless a human
    has reviewed every item (see compliance_label).
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field, asdict
from typing import Iterable

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from .db import ReferenceRecord, ReferenceSnapshot

LISTED = "listed"
POSSIBLE = "possible_match"
CONFLICTING = "conflicting_records"
UNKNOWN = "unknown"
NO_MATCH = "no_exact_match"

NOT_CLEARANCE = "No exact match in loaded reference data - NOT clearance, NOT a safety or legal determination."
DISCLAIMER = "Screening result - not legal advice or regulatory clearance."

CATEGORIES = {
    "carcinogenicity", "mutagenicity", "acute_toxicity", "chronic_toxicity",
    "reproductive_toxicity", "developmental_toxicity", "environmental_hazard",
    "environmental_toxicity", "irritation", "sensitization", "corrosivity",
    "flammability_reactivity", "regulatory",
}

_CAS_RE = re.compile(r"^\d{2,7}-\d{2}-\d$")


def valid_cas(cas: str) -> bool:
    if not _CAS_RE.match(cas or ""):
        return False
    digits = cas.replace("-", "")
    body, check = digits[:-1], int(digits[-1])
    total = sum(int(d) * i for i, d in enumerate(reversed(body), start=1))
    return total % 10 == check


def norm_name(name: str | None) -> str:
    return re.sub(r"[^a-z0-9]+", " ", (name or "").lower()).strip()


@dataclass
class Match:
    kind: str  # inchikey | cas | source_identifier | name
    category: str
    classification: str
    source: str
    source_url: str
    publication_date: str | None
    retrieval_date: str
    jurisdiction: str
    evidence_quality: str
    notes: str | None
    is_sample: bool
    record_id: int
    dataset_label: str
    dataset_sha256: str


@dataclass
class ScreenResult:
    status: str
    matches: list[Match] = field(default_factory=list)
    reasons: list[str] = field(default_factory=list)
    label: str = ""
    disclaimer: str = DISCLAIMER

    def to_dict(self) -> dict:
        return asdict(self)


def _match(rec: ReferenceRecord, kind: str, snapshot: ReferenceSnapshot) -> Match:
    return Match(
        kind=kind, category=rec.category, classification=rec.classification, source=rec.source,
        source_url=rec.source_url, publication_date=rec.publication_date,
        retrieval_date=rec.retrieval_date, jurisdiction=rec.jurisdiction,
        evidence_quality=rec.evidence_quality, notes=rec.notes, is_sample=snapshot.is_sample,
        record_id=rec.id, dataset_label=snapshot.label, dataset_sha256=snapshot.sha256,
    )


def active_record_count(s: Session) -> int:
    return len(s.execute(
        select(ReferenceRecord.id).join(ReferenceSnapshot, ReferenceRecord.snapshot_id == ReferenceSnapshot.id)
        .where(ReferenceSnapshot.active.is_(True))).all())


def screen(s: Session, *, inchikey: str | None = None, cas: str | None = None,
           source_identifier: str | None = None, name: str | None = None) -> ScreenResult:
    q = (select(ReferenceRecord, ReferenceSnapshot)
         .join(ReferenceSnapshot, ReferenceRecord.snapshot_id == ReferenceSnapshot.id)
         .where(ReferenceSnapshot.active.is_(True)))
    rows = s.execute(q).all()
    if not rows:
        return ScreenResult(UNKNOWN, reasons=["No active reference data loaded; nothing was screened."],
                            label="UNKNOWN - no reference data. Not clearance.")

    exact: list[Match] = []
    name_hits: list[Match] = []
    nn = norm_name(name)
    for rec, snapshot in rows:
        if inchikey and rec.inchikey and rec.inchikey.upper() == inchikey.upper():
            exact.append(_match(rec, "inchikey", snapshot)); continue
        if cas and rec.cas and rec.cas.strip() == cas.strip():
            exact.append(_match(rec, "cas", snapshot)); continue
        if source_identifier and rec.source_identifier and rec.source_identifier == source_identifier:
            exact.append(_match(rec, "source_identifier", snapshot)); continue
        if nn:
            names = {norm_name(rec.name)}
            if rec.aliases:
                try:
                    names |= {norm_name(a) for a in json.loads(rec.aliases)}
                except json.JSONDecodeError:
                    pass
            if nn in names - {""}:
                    name_hits.append(_match(rec, "name", snapshot))

    if exact:
        classes = {(m.category, m.classification) for m in exact}
        by_cat: dict[str, set[str]] = {}
        for m in exact:
            by_cat.setdefault(m.category, set()).add(m.classification)
        conflict = any(len(v) > 1 for v in by_cat.values())
        status = CONFLICTING if conflict else LISTED
        reasons = ["Exact identifier match (structure-level)."]
        if conflict:
            reasons.append("Records for the same category disagree; human review required.")
        label = ("CONFLICTING records - human review required." if conflict
                 else "LISTED in loaded reference data.")
        return ScreenResult(status, exact + name_hits, reasons, label)
    if name_hits:
        return ScreenResult(POSSIBLE, name_hits,
                            ["Name/alias-only match. Identity NOT confirmed by structure or CAS."],
                            "POSSIBLE match (name only) - confirm identity manually.")
    return ScreenResult(NO_MATCH, [], ["No exact identifier or name match in active reference data."],
                        NOT_CLEARANCE)


def compliance_label(results: Iterable[ScreenResult], reviewed_all: bool = False) -> str:
    """Overall label for a set of screened items.

    A 'passed' style label is deliberately unreachable unless every item is NO_EXACT_MATCH
    AND a human marked all items reviewed. Even then the wording is not a legal conclusion.
    """
    results = list(results)
    if not results:
        return "NOT SCREENED - nothing was supplied. Not clearance."
    statuses = {r.status for r in results}
    if statuses & {LISTED, CONFLICTING}:
        return "FLAGGED - listed or conflicting records present. Human review required. Not compliant."
    if statuses & {UNKNOWN, POSSIBLE}:
        return "UNRESOLVED - unknown or possible matches present. Human review required. Not compliant."
    if not reviewed_all:
        return "UNREVIEWED - no exact matches, but a reviewer has not signed off. Not clearance."
    return "REVIEWED, NO EXACT MATCH IN LOADED DATA - reviewer sign-off recorded. Not legal clearance."
