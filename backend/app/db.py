"""SQLite storage via SQLAlchemy. Schema is versioned with a simple migrations table."""
from __future__ import annotations

import datetime as dt
import json
import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

from alembic import command
from alembic.config import Config
from alembic.script import ScriptDirectory
from sqlalchemy import (Boolean, DateTime, Float, ForeignKey, Integer, String, Text,
                        create_engine, event, select)
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, sessionmaker

SCHEMA_VERSION = 2


def create_database_backup(source_path: Path, backup_path: Path) -> Path:
    source_path = Path(source_path).expanduser().resolve(strict=True)
    backup_path = Path(backup_path).expanduser().resolve()
    if source_path == backup_path:
        raise ValueError("Backup destination must differ from the source database.")
    if not source_path.is_file():
        raise FileNotFoundError(f"Database file not found: {source_path}")

    backup_path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    descriptor = os.open(backup_path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    os.close(descriptor)
    source = destination = None
    complete = False
    try:
        source = sqlite3.connect(source_path.as_uri() + "?mode=ro", uri=True)
        destination = sqlite3.connect(backup_path)
        source.backup(destination)
        result = destination.execute("PRAGMA integrity_check").fetchone()
        if result != ("ok",):
            raise sqlite3.DatabaseError(f"Backup integrity check failed: {result}")
        complete = True
        return backup_path
    finally:
        if destination is not None:
            destination.close()
        if source is not None:
            source.close()
        if not complete:
            backup_path.unlink(missing_ok=True)


def utcnow() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc)


class Base(DeclarativeBase):
    pass


class Project(Base):
    __tablename__ = "projects"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(200), unique=True)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Compound(Base):
    __tablename__ = "compounds"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    project_id: Mapped[int | None] = mapped_column(ForeignKey("projects.id"), nullable=True)
    input_smiles: Mapped[str] = mapped_column(Text)
    canonical_smiles: Mapped[str] = mapped_column(Text)
    inchikey: Mapped[str | None] = mapped_column(String(27), index=True)
    formula: Mapped[str | None] = mapped_column(String(100))
    mol_weight: Mapped[float | None] = mapped_column(Float)
    name: Mapped[str | None] = mapped_column(String(300))
    created_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class ReferenceSnapshot(Base):
    """A versioned import of reference data. Records belong to a snapshot; rollback = deactivate."""
    __tablename__ = "reference_snapshots"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    label: Mapped[str] = mapped_column(String(200))
    source_file: Mapped[str] = mapped_column(String(500))
    sha256: Mapped[str] = mapped_column(String(64))
    is_sample: Mapped[bool] = mapped_column(Boolean, default=False)  # non-regulatory test data
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    record_count: Mapped[int] = mapped_column(Integer, default=0)
    imported_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class ReferenceRecord(Base):
    __tablename__ = "reference_records"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    snapshot_id: Mapped[int] = mapped_column(ForeignKey("reference_snapshots.id"), index=True)
    inchikey: Mapped[str | None] = mapped_column(String(27), index=True)
    cas: Mapped[str | None] = mapped_column(String(20), index=True)
    source_identifier: Mapped[str | None] = mapped_column(String(200), index=True)
    name: Mapped[str | None] = mapped_column(String(500))
    aliases: Mapped[str | None] = mapped_column(Text)  # JSON list
    category: Mapped[str] = mapped_column(String(80))
    classification: Mapped[str] = mapped_column(String(300))
    source: Mapped[str] = mapped_column(String(300))
    source_url: Mapped[str] = mapped_column(String(1000))
    publication_date: Mapped[str | None] = mapped_column(String(40))
    retrieval_date: Mapped[str] = mapped_column(String(40))
    jurisdiction: Mapped[str] = mapped_column(String(80))
    evidence_quality: Mapped[str] = mapped_column(String(40))
    notes: Mapped[str | None] = mapped_column(Text)


class ScreeningResult(Base):
    __tablename__ = "screening_results"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    compound_id: Mapped[int | None] = mapped_column(ForeignKey("compounds.id"), nullable=True)
    status: Mapped[str] = mapped_column(String(30))
    detail_json: Mapped[str] = mapped_column(Text)
    reviewed: Mapped[bool] = mapped_column(Boolean, default=False)
    reviewer_note: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class EvidenceItem(Base):
    __tablename__ = "evidence_items"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    query: Mapped[str] = mapped_column(Text)
    provider: Mapped[str] = mapped_column(String(50))
    title: Mapped[str] = mapped_column(Text)
    url: Mapped[str] = mapped_column(String(2000))
    snippet: Mapped[str] = mapped_column(Text)
    domain: Mapped[str] = mapped_column(String(300))
    official: Mapped[bool] = mapped_column(Boolean, default=False)
    retrieved_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Job(Base):
    __tablename__ = "jobs"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    project_id: Mapped[int | None] = mapped_column(ForeignKey("projects.id"), nullable=True)
    kind: Mapped[str] = mapped_column(String(40))
    status: Mapped[str] = mapped_column(String(20))  # queued/running/done/failed/cancelled
    target_smiles: Mapped[str] = mapped_column(Text)
    config_json: Mapped[str] = mapped_column(Text, default="{}")
    pid: Mapped[int | None] = mapped_column(Integer)
    log_path: Mapped[str | None] = mapped_column(String(500))
    output_path: Mapped[str | None] = mapped_column(String(500))
    error: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    finished_at: Mapped[dt.datetime | None] = mapped_column(DateTime(timezone=True))


class AuditLog(Base):
    """Append-only record of settings/profile/data changes."""
    __tablename__ = "audit_log"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    action: Mapped[str] = mapped_column(String(80))
    detail_json: Mapped[str] = mapped_column(Text)


class Setting(Base):
    __tablename__ = "settings"
    key: Mapped[str] = mapped_column(String(80), primary_key=True)
    value: Mapped[str] = mapped_column(Text)


class SchemaMeta(Base):
    __tablename__ = "schema_meta"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    version: Mapped[int] = mapped_column(Integer)


class Database:
    def __init__(self, path):
        path = Path(path).expanduser().resolve()
        path.parent.mkdir(parents=True, exist_ok=True)
        self.path = path
        self.last_backup_path: Path | None = None
        self.engine = create_engine(f"sqlite:///{path}", future=True)

        @event.listens_for(self.engine, "connect")
        def _pragmas(conn, _):  # pragma: no cover - trivial
            cur = conn.cursor()
            cur.execute("PRAGMA foreign_keys=ON")
            cur.close()

        self._initialize_schema()
        self._Session = sessionmaker(self.engine, expire_on_commit=False)

    def _inspect_schema(self) -> tuple[str, str | int | None]:
        if not self.path.is_file() or self.path.stat().st_size == 0:
            return "fresh", None
        uri = self.path.as_uri() + "?mode=ro"
        conn = sqlite3.connect(uri, uri=True)
        try:
            tables = {row[0] for row in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            )}
            if not tables:
                return "fresh", None
            if "alembic_version" in tables:
                row = conn.execute("SELECT version_num FROM alembic_version LIMIT 1").fetchone()
                return "alembic", row[0] if row else None
            version_row = None
            if "schema_meta" in tables:
                version_row = conn.execute(
                    "SELECT version FROM schema_meta ORDER BY id LIMIT 1"
                ).fetchone()
            columns = ({row[1] for row in conn.execute("PRAGMA table_info(jobs)")}
                       if "jobs" in tables else set())
        finally:
            conn.close()
        version = version_row[0] if version_row else (
            1 if "jobs" in tables and "project_id" not in columns else SCHEMA_VERSION
        )
        return "legacy", int(version)

    def _backup_before_migration(self) -> Path:
        stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%S.%fZ")
        backup = self.path.with_name(f"{self.path.stem}.pre-migration-{stamp}{self.path.suffix}")
        create_database_backup(self.path, backup)
        self.last_backup_path = backup
        return backup

    def _alembic_config(self) -> Config:
        config = Config()
        config.set_main_option("script_location", str(Path(__file__).resolve().parents[2] / "migrations"))
        return config

    def _alembic(self, action: str, revision: str) -> None:
        config = self._alembic_config()
        with self.engine.connect() as connection:
            config.attributes["connection"] = connection
            getattr(command, action)(config, revision)

    def _initialize_schema(self) -> None:
        state, revision = self._inspect_schema()
        if state == "legacy":
            if int(revision) > SCHEMA_VERSION:
                raise RuntimeError(
                    f"Database schema version {revision} is newer than supported version {SCHEMA_VERSION}."
                )
            self._backup_before_migration()
            Base.metadata.create_all(self.engine)
            if int(revision) < SCHEMA_VERSION:
                self._alembic("stamp", "0001_legacy_v1")
                self._alembic("upgrade", "head")
            else:
                self._alembic("stamp", "head")
        elif state == "fresh":
            Base.metadata.create_all(self.engine)
            with self.engine.begin() as conn:
                conn.exec_driver_sql("INSERT INTO schema_meta (version) VALUES (?)", (SCHEMA_VERSION,))
            self._alembic("stamp", "head")
        else:
            head = ScriptDirectory.from_config(self._alembic_config()).get_current_head()
            if revision != head:
                self._backup_before_migration()
                if revision == "0001_legacy_v1":
                    Project.__table__.create(self.engine, checkfirst=True)
                    SchemaMeta.__table__.create(self.engine, checkfirst=True)
                self._alembic("upgrade", "head")
            Base.metadata.create_all(self.engine)

        with self.engine.begin() as conn:
            row = conn.exec_driver_sql("SELECT version FROM schema_meta ORDER BY id LIMIT 1").first()
            version = row[0] if row else SCHEMA_VERSION
            if version > SCHEMA_VERSION:
                raise RuntimeError(
                    f"Database schema version {version} is newer than supported version {SCHEMA_VERSION}."
                )
            if row is None:
                conn.exec_driver_sql("INSERT INTO schema_meta (version) VALUES (?)", (version,))
            if version != SCHEMA_VERSION:
                raise RuntimeError(
                    f"Database schema version {version} did not reach supported version {SCHEMA_VERSION}."
                )

    @contextmanager
    def session(self) -> Iterator[Session]:
        s = self._Session()
        try:
            yield s
            s.commit()
        except Exception:
            s.rollback()
            raise
        finally:
            s.close()

    def audit(self, action: str, detail: dict) -> None:
        with self.session() as s:
            s.add(AuditLog(action=action, detail_json=json.dumps(detail, default=str)))
