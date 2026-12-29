import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from backend.app.config import Settings  # noqa: E402
from backend.app.db import Database  # noqa: E402

SAMPLE = ROOT / "data" / "templates" / "sample_nonregulatory_test_data.csv"


def authenticated_test_client(app):
    client = TestClient(app)
    token = client.get("/api/session").json()["token"]
    client.headers["Authorization"] = f"Bearer {token}"
    return client


@pytest.fixture()
def settings(tmp_path, monkeypatch):
    monkeypatch.setenv("RETROSYNTH_HOME", str(tmp_path / "home"))
    monkeypatch.delenv("RETROSYNTH_SEARCH_API_KEY", raising=False)
    s = Settings()
    s.ensure_dirs()
    return s


@pytest.fixture()
def db(settings):
    return Database(settings.db_path)


@pytest.fixture()
def loaded_db(db):
    from backend.app import reference_data
    rep = reference_data.import_reference(db, SAMPLE.read_bytes(), SAMPLE.name, "sample", is_sample=True)
    assert not rep.errors, rep.errors
    return db
