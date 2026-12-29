# Retrosynth

A **local-first** molecular research workstation: validate structures with RDKit, run
retrosynthesis route search through [AiZynthFinder](https://github.com/MolecularAI/aizynthfinder),
and screen compounds against **your own source-attributed hazard/regulatory reference data**.

> **Research and review tool.** It is not a legal clearance engine, not a safety guarantee, and not
> lab automation. Screening result - not legal advice or regulatory clearance. Route suggestions
> require expert validation.

## Safety boundary (by design)
* It **screens and flags**; it does not rank, optimize or substitute routes to avoid chemical controls.
* "No exact match" is always shown as **not clearance**. It is never "safe", "legal" or "unregulated".
* Listed, conflicting, unknown or possible matches block any "compliant" label. A route is never
  labeled compliant by this software.
* The repository ships **no regulatory data**. Only clearly labeled sample test rows are included.

## Status (honest)
See [docs/STATUS.md](docs/STATUS.md). Short version: backend, screening, evidence adapter, reports and
tests work and pass here; saved molecules can be organized into projects; retrosynthesis requires the separately
downloaded model data, and useful complete routes have not yet been demonstrated for the sample targets. Route
reports can be printed or saved as PDF through the browser; the API does not generate PDF files. The web UI is an
early version. Screening provenance is reported with the imported dataset label and SHA-256; HTML, CSV, and JSON
report exports are supported. Live research evidence is not automatically associated with reports.

## Quick start (Pop!_OS / Ubuntu 24.04, x86_64)
```bash
scripts/install.sh            # micromamba env (Python 3.12), dependencies, frontend build
scripts/download_models.sh    # official AiZynthFinder model/stock assets; asks first
scripts/doctor.sh             # reports exactly what is missing
scripts/launch.sh             # http://127.0.0.1:8765 (loopback only)
```
The installer adds a **Retrosynth** app-menu entry and, when `~/Desktop` exists, a clickable Desktop icon.
Clicking it starts the local server and opens the browser UI; use `scripts/open_app.py` to launch it manually.
Closing the terminal window stops the server.
Development without the engine: `pip install -r requirements-dev.txt && pytest`
(tests that need the real engine are skipped, never faked).

## Privacy
* Local-only mode is **on** by default; external search is **off**. No telemetry.
* Live evidence lookup uses the Brave Search API (needs your key; see docs/EVIDENCE.md). The exact
  outbound request is shown first and requires confirmation. Only the query text is sent.
* API key: OS keyring preferred; `.env` fallback (git-ignored).
* Data lives in `~/MolecularAI` (override `RETROSYNTH_HOME`).

## Layout
**AI/engineer handoff: see [AI_HANDOFF.md](AI_HANDOFF.md).**

`backend/` FastAPI app - `frontend/` React UI - `tests/` - `data/templates/` - `scripts/` - `docs/`
