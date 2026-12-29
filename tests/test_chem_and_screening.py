import pytest

from backend.app import chem, reference_data, screening
from backend.app.screening import (CONFLICTING, LISTED, NO_MATCH, POSSIBLE, UNKNOWN, NOT_CLEARANCE,
                                   ScreenResult, compliance_label)
from conftest import SAMPLE


# ---- RDKit ---------------------------------------------------------------------------
def test_valid_benign_structures():
    r = chem.validate_smiles("CC(=O)Oc1ccccc1C(=O)O")
    assert r.valid and r.formula == "C9H8O4"
    assert r.inchikey == "BSYNRYMUTXBXSQ-UHFFFAOYSA-N"
    assert abs(r.mol_weight - 180.159) < 0.01
    assert chem.validate_smiles("CCO").inchikey == "LFQSCWFLJHTTHZ-UHFFFAOYSA-N"


@pytest.mark.parametrize("bad", ["", "   ", "C(C", "not a smiles", "c1ccccc", "C" * 6000])
def test_malformed_rejected(bad):
    r = chem.validate_smiles(bad)
    assert not r.valid and r.error


def test_normalization_is_reported_not_applied():
    r = chem.validate_smiles("CC(=O)[O-].[Na+]")
    assert r.valid
    assert r.canonical_smiles == "CC(=O)[O-].[Na+]"  # input structure not silently reduced
    assert any("multiple fragments" in c for c in r.normalization_changes)
    assert len(chem.fragments("CC(=O)[O-].[Na+]")) == 2


def test_sdf_and_mol_import():
    from rdkit import Chem
    block = Chem.MolToMolBlock(Chem.MolFromSmiles("CCO"))
    assert chem.validate_molblock(block).valid
    assert not chem.validate_molblock("garbage").valid
    recs = chem.parse_sdf_text(block + "\n$$$$\n")
    assert len(recs) == 1 and recs[0].valid


# ---- screening statuses --------------------------------------------------------------
def test_empty_reference_is_unknown_not_safe(db):
    with db.session() as s:
        r = screening.screen(s, inchikey="LFQSCWFLJHTTHZ-UHFFFAOYSA-N")
    assert r.status == UNKNOWN
    assert "not clearance" in r.label.lower()


def test_exact_inchikey_and_cas_match(loaded_db):
    with loaded_db.session() as s:
        by_key = screening.screen(s, inchikey=chem.validate_smiles("CC(=O)O").inchikey)
        by_cas = screening.screen(s, cas="64-19-7")
        aspirin = screening.screen(s, inchikey="BSYNRYMUTXBXSQ-UHFFFAOYSA-N")
    assert by_key.status == LISTED and by_key.matches[0].kind == "inchikey"
    assert by_key.matches[0].dataset_label == "sample"
    assert len(by_key.matches[0].dataset_sha256) == 64
    assert by_cas.status == LISTED and by_cas.matches[0].kind == "cas"
    assert aspirin.status == LISTED and aspirin.matches[0].is_sample


def test_source_identifier_match(loaded_db):
    with loaded_db.session() as s:
        r = screening.screen(s, source_identifier="SAMPLE-ASPIRIN")
    assert r.status == LISTED and r.matches[0].kind == "source_identifier"


def test_name_only_is_possible_never_listed(loaded_db):
    with loaded_db.session() as s:
        r = screening.screen(s, name="Acetic  ACID")
    assert r.status == POSSIBLE
    assert all(m.kind == "name" for m in r.matches)
    assert "NOT confirmed" in r.reasons[0] or "not confirmed" in r.reasons[0].lower()


def test_conflicting_records(loaded_db):
    with loaded_db.session() as s:
        r = screening.screen(s, inchikey="LFQSCWFLJHTTHZ-UHFFFAOYSA-N")
    assert r.status == CONFLICTING


def test_no_match_is_labeled_not_clearance(loaded_db):
    with loaded_db.session() as s:
        r = screening.screen(s, inchikey="XXXXXXXXXXXXXX-XXXXXXXXXX-X", name="unrelated thing")
    assert r.status == NO_MATCH
    assert r.label == NOT_CLEARANCE
    low = r.label.lower()
    assert "not clearance" in low
    for banned in ("safe", "legal", "unregulated", "approved"):
        assert banned not in low.replace("not a safety or legal", "")


def test_inactive_snapshot_not_used(loaded_db):
    snap = reference_data.list_snapshots(loaded_db)[0]["id"]
    reference_data.set_snapshot_active(loaded_db, snap, False)
    with loaded_db.session() as s:
        assert screening.screen(s, cas="64-19-7").status == UNKNOWN
    reference_data.set_snapshot_active(loaded_db, snap, True)  # rollback is reversible
    with loaded_db.session() as s:
        assert screening.screen(s, cas="64-19-7").status == LISTED


# ---- compliance label ----------------------------------------------------------------
@pytest.mark.parametrize("statuses", [
    [LISTED], [CONFLICTING], [UNKNOWN], [POSSIBLE], [NO_MATCH, LISTED], [NO_MATCH, UNKNOWN],
    [NO_MATCH, POSSIBLE], [NO_MATCH, CONFLICTING]])
def test_never_compliant_when_listed_unresolved_or_conflicting(statuses):
    for reviewed in (False, True):
        label = compliance_label([ScreenResult(s) for s in statuses], reviewed_all=reviewed).lower()
        assert "not compliant" in label


def test_unreviewed_no_match_is_not_cleared():
    assert "not clearance" in compliance_label([ScreenResult(NO_MATCH)]).lower()
    assert "not clearance" in compliance_label([]).lower()
    final = compliance_label([ScreenResult(NO_MATCH)], reviewed_all=True).lower()
    assert "not legal clearance" in final and "compliant" not in final.replace("not compliant", "")


# ---- data import ---------------------------------------------------------------------
def test_import_rejects_missing_provenance_all_or_nothing(db):
    bad = (b"inchikey,cas,name,category,classification,source,source_url,retrieval_date,jurisdiction,evidence_quality\n"
           b"LFQSCWFLJHTTHZ-UHFFFAOYSA-N,64-17-5,ethanol,regulatory,x,src,https://e.example,2026-01-01,US,high\n"
           b",,,regulatory,x,src,https://e.example,2026-01-01,US,high\n"
           b",64-17-6,x,regulatory,x,src,https://e.example,2026-01-01,US,high\n")
    rep = reference_data.import_reference(db, bad, "bad.csv", "bad")
    assert rep.errors and rep.accepted == 0 and rep.snapshot_id is None
    assert reference_data.list_snapshots(db) == []


def test_import_dedupes_and_records_checksum(db):
    row = (b"inchikey,cas,name,category,classification,source,source_url,retrieval_date,jurisdiction,evidence_quality\n"
           b"LFQSCWFLJHTTHZ-UHFFFAOYSA-N,64-17-5,ethanol,regulatory,x,src,https://e.example,2026-01-01,US,high\n")
    rep = reference_data.import_reference(db, row + row.split(b"\n")[1] + b"\n", "d.csv", "dup")
    assert rep.accepted == 1 and rep.warnings
    snap = reference_data.list_snapshots(db)[0]
    assert len(snap["sha256"]) == 64 and snap["is_sample"] is False


def test_import_marks_synthetic_fixture_as_sample_without_checkbox(db):
    rep = reference_data.import_reference(
        db, SAMPLE.read_bytes(), SAMPLE.name, "uploaded QA fixture", is_sample=False
    )

    assert rep.accepted == 4 and rep.warnings
    assert "labeled SAMPLE" in rep.warnings[0]
    snapshot = reference_data.list_snapshots(db)[0]
    assert snapshot["is_sample"] is True
    with db.session() as session:
        result = screening.screen(session, inchikey="LFQSCWFLJHTTHZ-UHFFFAOYSA-N")
    assert result.status == CONFLICTING
    assert all(match.is_sample for match in result.matches)


@pytest.mark.parametrize("category", [
    "reproductive_toxicity", "developmental_toxicity", "irritation", "sensitization",
    "flammability_reactivity", "corrosivity", "environmental_toxicity",
])
def test_additional_hazard_categories_are_supported(category):
    assert category in reference_data.CATEGORIES


def test_reference_import_rejects_malformed_json_members(db):
    with pytest.raises(ValueError, match="list of objects"):
        reference_data.parse_rows(b'["not a record"]', "records.json")


@pytest.mark.parametrize("inchikey,url", [
    ("11111111111111-1111111111-1", "https://example.org/source"),
    ("LFQSCWFLJHTTHZ-UHFFFAOYSA-N", "https://user:password@example.org/source"),
    ("LFQSCWFLJHTTHZ-UHFFFAOYSA-N", "https://[broken/source"),
    ("LFQSCWFLJHTTHZ-UHFFFAOYSA-N", "https://example.org:invalid/source"),
])
def test_reference_import_rejects_malformed_identifiers_and_source_urls(db, inchikey, url):
    record = (f"inchikey,category,classification,source,source_url,retrieval_date,jurisdiction,evidence_quality\n"
              f"{inchikey},carcinogenicity,test,source,{url},2026-01-01,US,high\n").encode()
    result = reference_data.import_reference(db, record, "invalid.csv", "invalid")
    assert result.errors and result.accepted == 0
    assert reference_data.list_snapshots(db) == []


def test_cas_checksum():
    assert screening.valid_cas("64-17-5") and screening.valid_cas("50-78-2")
    assert not screening.valid_cas("64-17-6") and not screening.valid_cas("abc")
