import sqlite3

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

    with migrated.session() as session:
        job = session.get(Job, 1)
        schema = session.get(SchemaMeta, 1)
        assert job is not None
        assert job.target_smiles == "CCO"
        assert job.project_id is None
        assert schema is not None and schema.version == 2
