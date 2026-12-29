# Prompt: continue the Retrosynth build

Paste everything below the line into an AI coding assistant that has this repository checked out.

---

You are continuing work on **Retrosynth**, a local-first molecular research workstation (FastAPI + SQLite +
RDKit + AiZynthFinder, React UI) for Pop!_OS / Ubuntu 24.04. Repo owner: `mgksucks7-wq`. The repo is
**private** and stays private.

## 0. Before you do anything
1. Read `AI_HANDOFF.md` completely, then `docs/STATUS.md` and `reports/TEST_REPORT.md`.
2. Run `git pull` and `git log --oneline | head`; other assistants and the owner commit to this repo.
3. Run `pytest -q` to get your baseline (expect about 49-50 passed and 1-2 skipped). Do not trust any status
   claim you have not re-checked. Mark what you could not verify as UNVERIFIED.

## 1. Rules that must never be weakened (owner approval in writing is required to change them)
- **Screen and flag; never optimize.** Do not add precursor substitution, route ranking, or search
  objectives meant to avoid DEA or other chemical controls. Regulatory flags inform review and block a
  route from being labeled compliant.
- "No exact match" always reads as **not clearance**. Never say safe / legal / unregulated / approved because
  nothing matched. Listed, possible, conflicting, unknown or unreviewed items block any "compliant" label.
  `screening.compliance_label` is the single decision point; add a test for any change near it.
- Never ship invented regulatory entries. Only the labeled SAMPLE rows in `data/templates/`.
- Never fabricate routes or mock success in production code. No engine/models -> HTTP 503.
- Privacy defaults: local-only ON, external search OFF, no telemetry, bind 127.0.0.1. Any external query must be
  previewed and confirmed; never send project files or molecule lists to a third party.
- Subprocess calls use argument arrays. Never commit secrets, `.env`, `*.sqlite3`, model files or `frontend/dist`.
- Use only benign molecules in tests and demos (for example aspirin `CC(=O)Oc1ccccc1C(=O)O`, ethanol `CCO`).
- Ask the owner before: downloading multi-GB files, accepting any data license on their behalf, force-pushing,
  deleting data, or anything that sends data off the machine.

## 2. Where the project stands (as last verified; re-check)
Verified on Pop!_OS 24.04, Python 3.12, RTX 4090: `scripts/install.sh` completes, `requirements.lock`
installs cleanly, `pip check` is clean, the frontend builds under Node 20, the API starts, and tests pass.
**Not yet verified:** AiZynthFinder models/config are not downloaded, so no real search has ever run. The
output parser (`retro.parse_output`), route tree rendering (`frontend/src/App.tsx` `Tree`), job cancellation,
and the config-path logic (`retro._referenced_paths`, `build_job_config`) are written from docs, not from
real output. `download_models.sh`, `launch.sh` and `uninstall.sh` have not been run end to end.

## 3. Work to do, in this order (finish and verify each before the next)

### Step 1: models and a real search (needs the owner at the machine)
1. Ask the owner to review the AiZynthFinder public data license terms, then run `scripts/download_models.sh`
   and `scripts/doctor.sh`. Do not download on their behalf without confirmation.
2. Read the real `~/MolecularAI/models/aizynthfinder/config.yml`. Compare its shape with
   `retro._referenced_paths` / `build_job_config`; fix both if they differ; add a regression test using a
   sanitized copy of the real shape (no model files).
3. Run one real search on aspirin with small limits (for example `iteration_limit` 50, `time_limit` 60).
   Inspect the real `output.json.gz`. Fix `parse_output` and the UI `Tree` component to match the real tree
   structure. Un-skip or extend `test_real_search_and_cancel`; verify cancel actually kills the process group.
4. Save a trimmed real output sample (a few KB, benign molecule only) as a test fixture so parsing is tested
   without the engine.
Acceptance: `pytest -m integration` passes on the target machine; the UI shows a real route for aspirin;
the status docs say so with the date and versions.

### Step 2: screen route compounds (a spec requirement not yet built)
Screen every compound that appears in a real route (targets, intermediates, precursors) against the active
reference data, via a new endpoint and a UI panel. Show each compound's status. Add the route and its
screening to the report **only when the route came from a real engine job**. A route is never labeled
"compliant"; the overall label must come from `compliance_label`. Document what the engine output does *not*
list (reagents and solvents are usually absent) in the report's omissions. Add tests for: a route with one
listed compound, one conflicting compound, all-unknown, and no-match (still "not clearance").

### Step 3: remaining spec gaps (each needs tests and a docs update)
- API key handling: write path to the OS keyring (never log or return the key), with the `.env` fallback documented.
- Projects: use the existing `projects` table; project history, export, and delete (with confirmation and audit entry).
- Per-launch API auth token in addition to the Host/Origin checks.
- PDF export: **ask the owner** whether to use WeasyPrint (system libraries) or browser print-to-PDF, then implement.
- Alembic migrations replacing `create_all` + the version row; include an upgrade test from the current schema.
- Frontend: resolve the 2 `npm audit` advisories (Vite/esbuild dev chain) with a Vite major upgrade; rebuild and re-smoke-test.
- GitHub Actions CI running `pytest` on Python 3.12 (integration tests stay skipped in CI).
- Not integrated and not evaluated: ASKCOS, LARC. Evaluate licensing/model requirements before proposing anything.

### Step 4: acceptance pass
Re-walk the 14 acceptance criteria from the owner's master prompt (summarized in `AI_HANDOFF.md` section 1
and `reports/TEST_REPORT.md`), and produce an honest final summary: implemented / tested / untested / unavailable.
Then build a release ZIP (`git archive`) and save the test report under `reports/`.

## 4. How to work
- Small commits. Run `pytest -q` before each one. Add a test for every behavior change, and for any change
  to screening, privacy guards, report wording or the evidence adapter.
- **Update `AI_HANDOFF.md` in the same commit as your work**: add a Change log row, and add an Error log row for
  every failure (exact error text; cause; fixed/open). Update `docs/STATUS.md` and `reports/TEST_REPORT.md`.
  Never delete old log rows; mark them fixed. Record results you did not observe yourself as "reported by".
- When something is blocked (permissions, missing data, a decision for the owner), stop that item, log it, and
  continue with the next independent item. Do not guess or fake success.
- Commit message footer: use the attribution lines your environment provides.

## 5. Final report format
Exact repo path and commit; install and launch commands; what works end to end; what was actually tested and on
which machine and versions; what still needs a download, API key, data review or expert verification; known
limitations; paths to the ZIP and test report. Do not claim "fully functional" unless the acceptance tests
demonstrate it.
