---
name: finish-retrosynth
description: Close the remaining spec gaps (migrations, CI, license notes, acceptance pass, release ZIP) with honest status
agent: agent
---

# Task: finish the remaining work and run the acceptance pass

Read `.github/copilot-instructions.md`, `AI_HANDOFF.md`, `docs/STATUS.md`, `reports/TEST_REPORT.md`. Pull first and run `pytest -q`.
Do items in order; commit after each green step; log every error with its exact text.

## 1. Migrations
Replace the manual versioned migration with Alembic (SQLAlchemy 2.x, SQLite). Keep the existing v1->v2 upgrade behavior. Tests: fresh DB
creates the current schema; a v1 database (build one in the test) upgrades and keeps jobs, compounds, reference snapshots, audit log and settings;
downgrade is not required. Update `docs/` and `scripts/` so install/launch run migrations safely and never touch `~/MolecularAI` data without a
backup copy (`retrosynth.sqlite3.bak-<timestamp>`).

## 2. CI
`.github/workflows` exists but has never run on GitHub. Check it for correctness (Python 3.12, `pip install -r requirements-dev.txt`,
`pytest -q`, Node 20, `npm ci && npm run build`; integration tests skipped). If you can, validate the YAML locally (for example with `actionlint`
if installed, else a YAML parse). Tell the owner to check the repo's Actions tab; do not claim CI passes until they report it.

## 3. Licenses and data terms
Update `docs/LICENSES.md` with the verified license of each direct dependency (read each package's metadata, do not guess), OPSIN, and AiZynthFinder.
The AiZynthFinder model/stock asset terms are **unverified**: say so, keep the "do not redistribute" notice, and list where the owner should
confirm them. Do not accept any license on the owner's behalf.

## 4. Gaps to confirm or close
- Browser print-to-PDF: keep as is unless the owner asks for server-side PDF; say plainly that the API returns no PDF.
- `uninstall.sh`: run its cancel path; do not remove the environment. Document the result.
- ASKCOS / LARC: write `docs/INTEGRATIONS.md` with what you could verify about licensing and model requirements (cite URLs). Do not integrate.
- CSV/SDF/MOL upload: add automated tests where the manual browser test is the only evidence.

## 5. Acceptance pass
Re-walk the 14 acceptance criteria from `AI_HANDOFF.md` section 1 and `reports/TEST_REPORT.md`. For each give pass / fail / untested with evidence
(command output, test name, or manual observation with date). Put the table in `reports/ACCEPTANCE.md`. Anything not demonstrated is "untested".

## 6. Release
Run the full suite and the UI build, then
`git archive --format=zip --prefix=retrosynth-0.2.0/ -o ../retrosynth-0.2.0.zip HEAD`. Do not include models, `.env`, databases or `frontend/dist`.
Push to `origin main` (if refused with 403, stop and report `gh auth status`; do not change credentials).

## Final response
Repo path and commit; install/launch commands; what works end to end; what was tested (machine, versions); what still needs a download, key, data
review or expert verification; known limitations; path to the ZIP, `reports/TEST_REPORT.md` and `reports/ACCEPTANCE.md`. Do not claim
"fully functional" unless the acceptance table shows it.
