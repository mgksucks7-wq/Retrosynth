import gzip
import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend.app import reports, retro
from backend.app.db import Job, ReferenceRecord, ReferenceSnapshot
from backend.app.main import create_app
from conftest import SAMPLE, authenticated_test_client

FIXTURE = Path(__file__).parent / "fixtures" / "route_tree_screening.json"
ASPIRIN = "CC(=O)Oc1ccccc1C(=O)O"


@pytest.fixture()
def client(settings, db):
    return authenticated_test_client(create_app(settings, db))


def store_job(db, settings, target=ASPIRIN, rows=None, status="done"):
    fixture = json.loads(FIXTURE.read_text())
    rows = rows if rows is not None else fixture["data"]
    output = settings.jobs_dir / "fixture-output.json.gz"
    with gzip.open(output, "wt", encoding="utf-8") as fh:
        json.dump({"data": rows}, fh)
    with db.session() as session:
        job = Job(kind="retrosynthesis", status=status, target_smiles=target,
                  config_json=json.dumps({"engine_version": "test-fixture", "limits": {"iteration_limit": 50}}),
                  output_path=str(output))
        session.add(job)
        session.flush()
        return job.id


def import_sample(client):
    response = client.post("/api/reference/import",
                           files={"file": (SAMPLE.name, SAMPLE.read_bytes(), "text/csv")},
                           data={"label": "sample only", "is_sample": "true"})
    assert response.status_code == 200


def test_route_screen_includes_target_and_lists_flagged_compound(client, settings, db):
    import_sample(client)
    job_id = store_job(db, settings)

    response = client.get(f"/api/retro/jobs/{job_id}/screen")
    assert response.status_code == 200
    result = response.json()
    by_smiles = {compound["smiles"]: compound for compound in result["compounds"]}
    assert by_smiles[ASPIRIN]["screen"]["status"] == "listed"
    assert by_smiles["CCO"]["screen"]["status"] == "conflicting_records"
    assert "FLAGGED" in result["overall"]
    assert result["engine_version"] == "test-fixture"
    assert result["omissions"] == ["Reagents/solvents not listed by the engine output were not screened."]


def test_conflicting_route_compound_blocks_clearance(client, settings, db):
    import_sample(client)
    rows = [{"trees": [{"type": "mol", "smiles": "CCO"}]}]
    job_id = store_job(db, settings, target="c1ccccc1", rows=rows)

    result = client.get(f"/api/retro/jobs/{job_id}/screen").json()
    ethanol = next(c for c in result["compounds"] if c["smiles"] == "CCO")
    assert ethanol["screen"]["status"] == "conflicting_records"
    assert "not compliant" in result["overall"].lower()


def test_all_unknown_route_is_unresolved(client, settings, db):
    job_id = store_job(db, settings)

    result = client.get(f"/api/retro/jobs/{job_id}/screen").json()
    assert {c["screen"]["status"] for c in result["compounds"]} == {"unknown"}
    assert "UNRESOLVED" in result["overall"]


def test_no_match_route_remains_not_clearance(client, settings, db):
    import_sample(client)
    rows = [{"trees": [{"type": "mol", "smiles": "c1ccccc1"}]}]
    job_id = store_job(db, settings, target="c1ccccc1", rows=rows)

    result = client.get(f"/api/retro/jobs/{job_id}/screen").json()
    assert {c["screen"]["status"] for c in result["compounds"]} == {"no_exact_match"}
    assert "not clearance" in result["overall"].lower()


def test_route_report_requires_completed_job_and_contains_real_job_data(client, settings, db):
    assert client.get("/api/retro/jobs/999/screen").status_code == 404
    running_id = store_job(db, settings, status="running")
    assert client.get(f"/api/retro/jobs/{running_id}/screen").status_code == 409
    assert client.get("/api/retro/jobs/999/report").status_code == 404

    import_sample(client)
    job_id = store_job(db, settings)
    response = client.get(f"/api/retro/jobs/{job_id}/report")
    assert response.status_code == 200
    assert "Engine route trees" in response.text
    assert ASPIRIN in response.text and "test-fixture" in response.text
    assert "No route data included" not in response.text
    csv_response = client.get(f"/api/retro/jobs/{job_id}/report?format=csv")
    assert csv_response.status_code == 200 and "record_type,route_index,target" in csv_response.text
    assert "route_tree" in csv_response.text and ASPIRIN in csv_response.text
    assert "not clearance" in reports.overall_label(
        [{"screen": {"status": "no_exact_match"}, "reviewed": False}]
    ).lower()


def test_route_tree_parser_collects_unique_smiles_and_locations():
    rows = json.loads(FIXTURE.read_text())["data"]
    molecules = retro.route_molecules(rows)
    assert {m["smiles"] for m in molecules} == {ASPIRIN, "CCO", "CC(=O)O"}
    aspirin = next(m for m in molecules if m["smiles"] == ASPIRIN)
    assert aspirin["locations"] == [{"row": 0, "route": 0, "path": []}]


def test_non_sample_exact_target_match_blocks_route_generation(client, db):
    with db.session() as session:
        snapshot = ReferenceSnapshot(label="test", source_file="test.csv", sha256="0" * 64,
                                     is_sample=False, active=True, record_count=1)
        session.add(snapshot)
        session.flush()
        session.add(ReferenceRecord(
            snapshot_id=snapshot.id, inchikey="BSYNRYMUTXBXSQ-UHFFFAOYSA-N", cas=None,
            source_identifier=None, name="test target", aliases=None, category="regulatory",
            classification="test-only user reference", source="test source",
            source_url="https://example.invalid/test", publication_date=None, retrieval_date="2026-12-29",
            jurisdiction="test", evidence_quality="test", notes="not real regulatory data",
        ))

    response = client.post("/api/retro/jobs", json={"smiles": ASPIRIN})
    assert response.status_code == 403
    assert "route generation is blocked" in response.json()["detail"]
