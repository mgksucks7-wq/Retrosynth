import gzip
import csv
import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend.app import chem, reports, retro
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
    route_csv = list(csv.DictReader(csv_response.text.splitlines()))
    assert any(row["dataset_label"] == "sample only" and row["dataset_sha256"] for row in route_csv)
    assert all(len(row) == len(route_csv[0]) for row in route_csv)
    json_report = client.get(f"/api/retro/jobs/{job_id}/report?format=json").json()
    assert json_report["report_type"] == "retrosynthesis"
    assert json_report["search"]["engine_version"] == "test-fixture"
    assert json_report["data_versions"][0]["label"] == "sample only"
    assert json_report["screening"]["compounds"][0]["validation_status"] == "valid"
    assert json_report["research_evidence_included"] is False
    assert "not clearance" in reports.overall_label(
        [{"screen": {"status": "no_exact_match"}, "reviewed": False}]
    ).lower()


def test_route_tree_parser_collects_unique_smiles_and_locations():
    rows = json.loads(FIXTURE.read_text())["data"]
    molecules = retro.route_molecules(rows)
    assert {m["smiles"] for m in molecules} == {ASPIRIN, "CCO", "CC(=O)O"}
    aspirin = next(m for m in molecules if m["smiles"] == ASPIRIN)
    assert aspirin["locations"] == [{"row": 0, "route": 0, "path": []}]


def test_real_solved_tree_parser_extracts_every_molecule_location(tmp_path):
    source = json.loads((FIXTURE.parent / "aizynth_4_4_1_ibuprofen_solved.json").read_text())
    output = tmp_path / "output.json.gz"
    with gzip.open(output, "wt", encoding="utf-8") as fh:
        json.dump(source, fh)

    parsed = retro.parse_output(output)
    row = parsed["rows"][0]
    tree = row["trees"][0]
    assert row["is_solved"] is True
    assert row["number_of_steps"] == 3
    assert tree["metadata"]["is_solved"] is True
    assert tree["scores"]["number of reactions"] == 3

    nodes = []

    def collect(node):
        nodes.append(node)
        for child in node.get("children", []):
            collect(child)

    collect(tree)
    assert [node["type"] for node in nodes].count("mol") == 6
    assert [node["type"] for node in nodes].count("reaction") == 3
    assert all(node["metadata"]["policy_name"] == "uspto"
               for node in nodes if node["type"] == "reaction")
    assert [node["smiles"] for node in nodes if node["type"] == "mol" and node["in_stock"]] == [
        "CC(=O)O", "CS(C)=O", "CC(=O)c1ccc(CC(C)C)cc1",
    ]

    molecules = retro.route_molecules(parsed["rows"])
    assert [(item["smiles"], item["locations"][0]["path"]) for item in molecules] == [
        ("CC(C)Cc1ccc(C(C)C(=O)O)cc1", []),
        ("CC(=O)O", [0, 0]),
        ("CC(C)Cc1ccc(C(C)C=O)cc1", [0, 1]),
        ("CC(C)Cc1ccc(C2(C)CO2)cc1", [0, 1, 0, 0]),
        ("CS(C)=O", [0, 1, 0, 0, 0, 0]),
        ("CC(=O)c1ccc(CC(C)C)cc1", [0, 1, 0, 0, 0, 1]),
    ]


def test_route_search_is_independent_of_non_sample_screening_result(client, db, monkeypatch):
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

    received = {}

    def fake_start(self, smiles, limits=None, starter_inchikeys=None, project_id=None):
        received["smiles"] = smiles
        received["project_id"] = project_id
        return 42

    monkeypatch.setattr(retro.JobRunner, "start", fake_start)
    screening = client.post("/api/screen", json={"smiles": ASPIRIN})
    assert screening.status_code == 200
    assert screening.json()["screen"]["status"] == "listed"

    response = client.post("/api/retro/jobs", json={"smiles": ASPIRIN})
    assert response.status_code == 200
    assert response.json()["job_id"] == 42
    assert received == {"smiles": ASPIRIN, "project_id": None}


def test_route_start_validates_and_passes_user_starter_chemicals(settings, db, monkeypatch):
    received = {}

    def fake_start(self, smiles, limits=None, starter_inchikeys=None, project_id=None):
        received.update(smiles=smiles, limits=limits, starter_inchikeys=starter_inchikeys,
                        project_id=project_id)
        return 42

    monkeypatch.setattr(retro.JobRunner, "start", fake_start)
    client = authenticated_test_client(create_app(settings, db))
    payload = {
        "smiles": ASPIRIN,
        "starter_smiles": ["CCO", "C(C)O", "CC(=O)O"],
        "iteration_limit": 50,
    }

    response = client.post("/api/retro/jobs", json=payload)

    assert response.status_code == 200
    assert response.json()["job_id"] == 42
    assert received["smiles"] == ASPIRIN
    assert received["limits"] == {"iteration_limit": 50}
    assert received["project_id"] is None
    assert received["starter_inchikeys"] == [
        chem.validate_smiles("CCO").inchikey,
        chem.validate_smiles("CC(=O)O").inchikey,
    ]

    default_stock = client.post("/api/retro/jobs", json={"smiles": ASPIRIN})
    assert default_stock.status_code == 200
    assert received["starter_inchikeys"] is None

    invalid = client.post("/api/retro/jobs", json={**payload, "starter_smiles": ["C(C"]})
    assert invalid.status_code == 422
    assert "Starting material 1 is invalid" in invalid.json()["detail"]
    empty = client.post("/api/retro/jobs", json={**payload, "starter_smiles": []})
    assert empty.status_code == 422
