"""Integration tests: run ONLY when AiZynthFinder and its models are really installed.
They never fake routes. In a plain checkout they are skipped (and reported as skipped)."""
import gzip
import json
import os
import stat
import time
from pathlib import Path

import pytest
import yaml
from sqlalchemy import select

from backend.app import chem, retro
from backend.app.db import Job

FIXTURES = Path(__file__).parent / "fixtures"


@pytest.fixture()
def real_backend(settings):
    d = retro.diagnostics(settings)
    if not d.ready:
        pytest.skip("AiZynthFinder/models not installed: " + " ".join(d.messages))
    return settings


def test_diagnostics_report_missing_accurately(settings):
    d = retro.diagnostics(settings)
    if d.engine_installed:
        pytest.skip("engine is installed here")
    assert not d.engine_installed and not d.ready
    assert any("aizynthcli not found" in m for m in d.messages)
    assert any("config not found" in m for m in d.messages)


def test_missing_model_file_detected(settings, tmp_path, monkeypatch):
    cfg = tmp_path / "config.yml"
    cfg.write_text("expansion:\n  default:\n    - missing.onnx\n    - missing.csv.gz\n  policy_model: missing-policy.onnx\nstock:\n  zinc: missing.hdf5\n")
    monkeypatch.setenv("AIZYNTH_CONFIG", str(cfg))
    d = retro.diagnostics(settings)
    assert d.config_found and not d.ready
    assert len(d.files_missing) == 4

    job_dir = tmp_path / "job"
    job_dir.mkdir()
    copied = yaml.safe_load(retro.build_job_config(settings, {}, job_dir).read_text())
    assert copied["expansion"]["default"] == [
        str(tmp_path / "missing.onnx"), str(tmp_path / "missing.csv.gz"),
    ]
    assert copied["expansion"]["policy_model"] == str(tmp_path / "missing-policy.onnx")
    assert copied["stock"]["zinc"] == str(tmp_path / "missing.hdf5")


def test_real_downloaded_config_shape_with_sanitized_relative_paths(settings, tmp_path, monkeypatch):
    cfg = tmp_path / "config.yml"
    cfg.write_text(
        "expansion:\n"
        "  uspto:\n"
        "    - models/uspto_model.onnx\n"
        "    - templates/uspto_templates.csv.gz\n"
        "  ringbreaker:\n"
        "    - models/ringbreaker.onnx\n"
        "    - templates/ringbreaker.csv.gz\n"
        "filter:\n"
        "  uspto: models/filter.onnx\n"
        "stock:\n"
        "  zinc: stock/zinc.hdf5\n"
    )
    monkeypatch.setenv("AIZYNTH_CONFIG", str(cfg))
    d = retro.diagnostics(settings)
    assert not d.ready and len(d.files_missing) == 6

    job_dir = tmp_path / "job"
    job_dir.mkdir()
    copied = yaml.safe_load(retro.build_job_config(settings, {}, job_dir).read_text())
    paths = retro._referenced_paths(copied)
    assert len(paths) == 6 and all(Path(path).is_absolute() for path in paths)
    assert list(copied["expansion"]) == ["uspto", "ringbreaker"]
    assert retro._configured_stocks(job_dir / "config.yml") == ["zinc"]


def test_job_config_uses_only_user_starters_when_supplied(settings, tmp_path, monkeypatch):
    config = tmp_path / "config.yml"
    config.write_text(
        "stock:\n"
        "  zinc: stock/zinc.hdf5\n"
        "  stop_criteria:\n"
        "    price: 10\n"
    )
    monkeypatch.setenv("AIZYNTH_CONFIG", str(config))
    job_dir = tmp_path / "job"
    job_dir.mkdir()
    ethanol_key = "LFQSCWFLJHTTHZ-UHFFFAOYSA-N"

    copied_path = retro.build_job_config(settings, {}, job_dir, [ethanol_key])
    copied = yaml.safe_load(copied_path.read_text())

    assert copied["stock"] == {
        "user_starters": {"type": "inchiset", "path": str(job_dir / "starter_inchikeys.txt")},
        "stop_criteria": {"price": 10},
    }
    starter_file = job_dir / "starter_inchikeys.txt"
    assert starter_file.read_text() == ethanol_key + "\n"
    assert stat.S_IMODE(starter_file.stat().st_mode) == 0o600
    assert retro._configured_stocks(copied_path) == ["user_starters"]
    assert retro._referenced_paths(copied) == [str(job_dir / "starter_inchikeys.txt")]


def test_parse_output_from_real_aspirin_search(tmp_path):
    source = json.loads((FIXTURES / "aizynth_4_4_1_aspirin_unsolved.json").read_text())
    output = tmp_path / "output.json.gz"
    with gzip.open(output, "wt", encoding="utf-8") as fh:
        json.dump(source, fh)

    result = retro.parse_output(output)
    row = result["rows"][0]
    assert row["target"] == "CC(=O)Oc1ccccc1C(=O)O"
    assert row["is_solved"] is False
    assert row["trees"][0]["type"] == "mol"
    assert "scores" in row["trees"][0] and "scores" in result["note"]


def test_limits_validated():
    assert retro.clamp_limits({"iteration_limit": 10}) == {"iteration_limit": 10}
    with pytest.raises(ValueError):
        retro.clamp_limits({"iteration_limit": 10**9})
    with pytest.raises(ValueError):
        retro.clamp_limits({"time_limit": 0})


def test_missing_selectable_stock_rejected_before_creating_job(settings, db, tmp_path, monkeypatch):
    config = tmp_path / "config.yml"
    config.write_text("stock:\n  stop_criteria:\n    price: 10\n")
    monkeypatch.setenv("AIZYNTH_CONFIG", str(config))
    monkeypatch.setattr(retro, "diagnostics", lambda _: retro.Diagnostics(
        True, "aizynthcli", "4.4.1", str(config), True, [], True, [],
    ))

    with pytest.raises(RuntimeError, match="no selectable stock entries"):
        retro.JobRunner(settings, db).start("CCO")
    with db.session() as session:
        assert session.scalar(select(Job.id)) is None


def test_engine_start_failure_marks_job_failed_and_closes_log(settings, db, tmp_path, monkeypatch):
    config = tmp_path / "config.yml"
    config.write_text("stock:\n  zinc: /tmp/zinc.hdf5\n")
    monkeypatch.setenv("AIZYNTH_CONFIG", str(config))
    monkeypatch.setattr(retro, "diagnostics", lambda _: retro.Diagnostics(
        True, "/fake/aizynthcli", "4.4.1", str(config), True, [], True, [],
    ))
    captured = {}

    def fail_start(*args, **kwargs):
        captured["log"] = kwargs["stdout"]
        raise PermissionError("permission denied")

    monkeypatch.setattr(retro.subprocess, "Popen", fail_start)
    runner = retro.JobRunner(settings, db)

    with pytest.raises(RuntimeError, match="Could not prepare or start AiZynthFinder job"):
        runner.start("CCO")

    assert captured["log"].closed
    with db.session() as session:
        job = session.scalar(select(Job))
        assert job.status == "failed"
        assert "permission denied" in job.error
        assert job.finished_at is not None


@pytest.mark.integration
def test_real_search_and_cancel(real_backend, db):
    runner = retro.JobRunner(real_backend, db)
    job = runner.start("CC(=O)O", {"iteration_limit": 20, "time_limit": 30})
    deadline = time.time() + 240
    while time.time() < deadline:
        info = runner.result(job)
        if info["status"] != "running":
            break
        time.sleep(2)
    assert info["status"] == "done", info
    row = info["result"]["rows"][0]
    assert row["stock_info"]["CC(=O)O"] == ["zinc"]
    assert row["precursors_availability"] == "zinc"
    assert "scores" in info["result"]["note"]
    starter_key = chem.validate_smiles("CCO").inchikey
    custom_job = runner.start("CCO", {"iteration_limit": 20, "time_limit": 30},
                              starter_inchikeys=[starter_key])
    deadline = time.time() + 240
    while time.time() < deadline:
        custom_info = runner.result(custom_job)
        if custom_info["status"] != "running":
            break
        time.sleep(2)
    assert custom_info["status"] == "done", custom_info
    assert custom_info["result"]["rows"][0]["stock_info"]["CCO"] == ["user_starters"]
    job2 = runner.start("CC(=O)Oc1ccccc1C(=O)O", {"iteration_limit": 5000, "time_limit": 3000})
    assert runner.cancel(job2) and runner.result(job2)["status"] == "cancelled"
    with db.session() as s:
        pid = s.scalar(select(Job.pid).where(Job.id == job2))
    with pytest.raises(ProcessLookupError):
        os.killpg(pid, 0)
