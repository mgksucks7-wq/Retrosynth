import sqlite3
import stat

from backend.app.db import Database, Job, SchemaMeta


def test_v1_database_migration_adds_project_link_without_losing_jobs(tmp_path):
    database_path = tmp_path / "existing.sqlite3"
    connection = sqlite3.connect(database_path)
    connection.executescript("""
        CREATE TABLE schema_meta (id INTEGER PRIMARY KEY, version INTEGER NOT NULL);
        INSERT INTO schema_meta (version) VALUES (1);
        CREATE TABLE jobs (
            id INTEGER PRIMARY KEY,
            kind VARCHAR(40) NOT NULL,
            status VARCHAR(20) NOT NULL,
            target_smiles TEXT NOT NULL,
            config_json TEXT NOT NULL,
            pid INTEGER,
            log_path VARCHAR(500),
            output_path VARCHAR(500),
            error TEXT,
            created_at DATETIME NOT NULL,
            finished_at DATETIME
        );
        INSERT INTO jobs (kind, status, target_smiles, config_json, created_at)
        VALUES ('retrosynthesis', 'done', 'CCO', '{}', '2026-12-29 12:00:00.000000');
    """)
    connection.commit()
    connection.close()

    migrated = Database(database_path)
    backup_path = migrated.last_backup_path
    assert backup_path is not None and backup_path.is_file()
    assert stat.S_IMODE(backup_path.stat().st_mode) == 0o600
    with sqlite3.connect(backup_path) as backup:
        backup_version = backup.execute("SELECT version FROM schema_meta").fetchone()[0]
        backup_columns = {row[1] for row in backup.execute("PRAGMA table_info(jobs)")}
        backup_target = backup.execute("SELECT target_smiles FROM jobs WHERE id=1").fetchone()[0]
    assert backup_version == 1
    assert "project_id" not in backup_columns
    assert backup_target == "CCO"

    with migrated.session() as session:
        job = session.get(Job, 1)
        schema = session.get(SchemaMeta, 1)
        assert job is not None
        assert job.target_smiles == "CCO"
        assert job.project_id is None
        assert schema is not None and schema.version == 2
    with migrated.engine.connect() as connection:
        assert connection.exec_driver_sql(
            "SELECT version_num FROM alembic_version"
        ).scalar_one() == "0002_project_link"
        assert connection.exec_driver_sql("PRAGMA foreign_key_list(jobs)").all()


def test_fresh_database_is_stamped_at_current_alembic_revision(tmp_path):
    database = Database(tmp_path / "fresh.sqlite3")
    assert database.last_backup_path is None
    with database.engine.connect() as connection:
        assert connection.exec_driver_sql(
            "SELECT version_num FROM alembic_version"
        ).scalar_one() == "0002_project_link"
        assert connection.exec_driver_sql(
            "SELECT version FROM schema_meta"
        ).scalar_one() == 2
