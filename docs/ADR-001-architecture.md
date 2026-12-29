# ADR-001: Architecture

* **Python 3.12 + micromamba.** AiZynthFinder 4.4.x requires Python 3.10-3.12; the app environment
  and dependency lock target 3.12.
* **FastAPI + SQLite (SQLAlchemy).** Single-user local app. Schema creation uses `create_all` and
  `schema_meta`; the current versioned migration upgrades v1 jobs with an optional project link.
  Alembic is not wired up.
* **AiZynthFinder via `aizynthcli` subprocess.** Argument arrays, an isolated process group, hard
  timeout, and SIGTERM/SIGKILL cancellation keep searches cancellable. Configured stock is used by
  default; an optional per-search starter list replaces it. ASKCOS and LARC are not integrated.
* **Projects** organize saved molecules and searches. Deleting a project preserves and unassigns its
  records; project JSON export exists, but import/restore does not.
* **Screening is data-driven.** No regulatory data ships with the app. Results come from imported
  source-attributed reference records; all-or-nothing imports are SHA-256 snapshot-versioned and
  can be activated/deactivated. Findings and reports retain the snapshot label and hash.
* **Evidence lookup** is an optional documented search API adapter. It is off by default and guarded
  by local-only mode, user confirmation, rate limiting, and caching. Results are research leads,
  not verified regulatory evidence.
* **API protection:** loopback bind, Host and Origin checks, and a random per-launch bearer token
  protect API requests.
* **Reports:** HTML and CSV screening/route reports and JSON reports are available. The UI can open
  HTML in the browser print dialog for Save as PDF; the API does not generate PDF files.
* **Limits:** no local LLM, route-graph visualization library, in-place database restore workflow, or multi-user
  task queue is implemented.
