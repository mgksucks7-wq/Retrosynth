import sqlite3
import stat
import subprocess
import sys
from pathlib import Path

import pytest

from backend.app.db import create_database_backup


ROOT = Path(__file__).resolve().parents[1]


def test_manual_backup_preserves_database_and_restricts_permissions(tmp_path):
    source = tmp_path / "source.sqlite3"
    with sqlite3.connect(source) as connection:
        connection.execute("CREATE TABLE example (value TEXT)")
        connection.execute("INSERT INTO example VALUES ('preserved')")

    backup = create_database_backup(source, tmp_path / "backups" / "copy.sqlite3")

    assert stat.S_IMODE(backup.stat().st_mode) == 0o600
    with sqlite3.connect(backup) as connection:
        assert connection.execute("PRAGMA integrity_check").fetchone() == ("ok",)
        assert connection.execute("SELECT value FROM example").fetchone() == ("preserved",)


def test_backup_command_uses_explicit_paths_and_reports_success(tmp_path):
    source = tmp_path / "source.sqlite3"
    backup = tmp_path / "backup.sqlite3"
    with sqlite3.connect(source) as connection:
        connection.execute("CREATE TABLE example (value TEXT)")
        connection.execute("INSERT INTO example VALUES ('preserved')")

    result = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "backup_database.py"),
         "--source", str(source), "--output", str(backup)],
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0, result.stderr
    assert "Verified SQLite backup created:" in result.stdout
    assert stat.S_IMODE(backup.stat().st_mode) == 0o600
    with sqlite3.connect(backup) as connection:
        assert connection.execute("SELECT value FROM example").fetchone() == ("preserved",)


def test_restore_command_copies_to_new_file_without_changing_backup(tmp_path):
    backup = tmp_path / "backup.sqlite3"
    restored = tmp_path / "recovered" / "retrosynth.sqlite3"
    with sqlite3.connect(backup) as connection:
        connection.execute("CREATE TABLE example (value TEXT)")
        connection.execute("INSERT INTO example VALUES ('preserved')")

    result = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "backup_database.py"),
         "--restore", str(backup), "--output", str(restored)],
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0, result.stderr
    assert "Verified database copy restored to:" in result.stdout
    assert backup.is_file()
    assert stat.S_IMODE(restored.stat().st_mode) == 0o600
    with sqlite3.connect(restored) as connection:
        assert connection.execute("PRAGMA integrity_check").fetchone() == ("ok",)
        assert connection.execute("SELECT value FROM example").fetchone() == ("preserved",)


def test_manual_backup_refuses_same_path_or_overwrite(tmp_path):
    source = tmp_path / "source.sqlite3"
    with sqlite3.connect(source) as connection:
        connection.execute("CREATE TABLE example (value TEXT)")

    with pytest.raises(ValueError, match="must differ"):
        create_database_backup(source, source)

    existing = tmp_path / "existing.sqlite3"
    existing.write_bytes(b"leave this file unchanged")
    with pytest.raises(FileExistsError):
        create_database_backup(source, existing)
    assert existing.read_bytes() == b"leave this file unchanged"
