# ADR-001: Architecture

* **Python 3.12 + micromamba.** AiZynthFinder 4.4.x requires Python 3.10-3.12 (verified on PyPI,
  Dec 2026), so the app env is pinned to 3.12 (matches requirements.lock, built on 3.12.3) in an isolated micromamba env.
* **FastAPI + SQLite (SQLAlchemy).** Single-user local app. Schema is created with `create_all` and a
  `schema_meta` version row. **Alembic is not yet wired up**; add migrations before changing the schema.
* **AiZynthFinder via `aizynthcli` subprocess** (argument array, own process group, hard timeout,
  cancel via SIGTERM/SIGKILL). Chosen over importing it in-process for isolation and cancellation.
  ASKCOS and LARC are **not integrated** (not evaluated for licensing/model requirements).
* **Screening is data-driven.** No built-in regulatory knowledge; matches come only from imported,
  provenance-complete records. Imports are all-or-nothing and snapshot-versioned; rollback deactivates.
* **Evidence lookup** is an adapter around a documented search API. Off by default, guarded by
  local-only mode, confirmation, rate limiting and caching. Results are leads, not evidence.
* **API protection:** loopback bind, Host and Origin checks (DNS-rebinding/CSRF). No auth token yet.
* **Not implemented:** PDF export, task queue beyond one subprocess per job, graph library for routes.
