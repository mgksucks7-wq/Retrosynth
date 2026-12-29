"""Integration tests: run ONLY when AiZynthFinder and its models are really installed.
They never fake routes. In a plain checkout they are skipped (and reported as skipped)."""
import time

import pytest
import yaml

from backend.app import retro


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


def test_limits_validated():
    assert retro.clamp_limits({"iteration_limit": 10}) == {"iteration_limit": 10}
    with pytest.raises(ValueError):
        retro.clamp_limits({"iteration_limit": 10**9})
    with pytest.raises(ValueError):
        retro.clamp_limits({"time_limit": 0})


@pytest.mark.integration
def test_real_search_and_cancel(real_backend, db):
    runner = retro.JobRunner(real_backend, db)
    job = runner.start("CC(=O)Oc1ccccc1C(=O)O", {"iteration_limit": 20, "time_limit": 30})
    deadline = time.time() + 240
    while time.time() < deadline:
        info = runner.result(job)
        if info["status"] != "running":
            break
        time.sleep(2)
    assert info["status"] == "done", info
    assert info["result"]["rows"] and "scores" in info["result"]["note"]
    job2 = runner.start("CC(=O)Oc1ccccc1C(=O)O", {"iteration_limit": 5000, "time_limit": 3000})
    assert runner.cancel(job2) and runner.result(job2)["status"] == "cancelled"
