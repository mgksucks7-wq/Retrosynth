---
name: build-retrosynth
description: Finish and verify the whole Retrosynth build, step by step, with tests and honest status docs
agent: agent
---

# Task: completely finish the Retrosynth build

You are an autonomous senior engineer (cheminformatics, ML, Linux packaging, QA). Finish this repository so it is an
installable, locally operated molecular research app, then prove it with tests. **Do not stop at a plan, skeleton or
placeholder. Implement, run, fix, repeat.** If something cannot be done or verified, record exactly why in
`AI_HANDOFF.md` and continue with the next independent item. Never fake success.

The standing rules in `.github/copilot-instructions.md` apply to everything below. Re-read them now, plus
`AI_HANDOFF.md`, `docs/STATUS.md` and `reports/TEST_REPORT.md`.

## Phase 0: baseline (do this first)
1. `git pull`; `git log --oneline | head`. Activate the env: `micromamba activate retrosynth` (or prefix commands with
   `micromamba run -n retrosynth`).
2. `pytest -q`. Expect about 49-50 passed and 1-2 skipped. `scripts/doctor.sh`. Note exactly what is missing.
3. Make a task list from the phases below and work through it in order. Commit locally after each green step.

## Phase 1: real engine (needs the owner at the machine)
1. Ask the owner in chat: "Have you reviewed the AiZynthFinder public data license terms, and may I run
   `scripts/download_models.sh` (several GB)?" Wait for an explicit yes. The script also asks y/N in the terminal.
2. Run it, then `scripts/doctor.sh`. Read the real `~/MolecularAI/models/aizynthfinder/config.yml`.
3. Compare its real shape with `retro._referenced_paths` and `retro.build_job_config`. Fix both if they differ. Add a
   regression test from a sanitized copy of the real shape (no model files in git).
4. Run one real search on aspirin with small limits (`iteration_limit` 50, `time_limit` 60) through the API/UI. Inspect the real
   `output.json.gz`. Fix `retro.parse_output` and the UI `Tree` component to the real structure.
5. Save a trimmed real output sample (a few KB, benign molecule) as a fixture so parsing is tested without the engine.
6. Un-skip or extend `test_real_search_and_cancel`; verify cancel kills the whole process group and the job shows `cancelled`.
   Run `pytest -m integration`.
Done when: the UI shows a real aspirin route, integration tests pass on this machine, and STATUS.md records versions and date.

## Phase 2: screen every compound in a real route (spec requirement, not built yet)
- Add an endpoint and UI panel that extracts every molecule from a **real engine job's** route trees (target, intermediates,
  precursors), validates each with RDKit, and screens each against the active reference data.
- Show per-compound status and the overall label from `screening.compliance_label`. A route is never labeled compliant.
- Reports include route data only when it came from a real job, plus the engine version, config and limits. List omissions
  (reagents and solvents are usually absent from engine output).
- Tests: route with one listed compound; one conflicting; all unknown; all no-match (still "not clearance"); job from a
  fixture; no route data when no job exists.

## Phase 3: remaining spec gaps (each with tests and docs)
1. **API key**: write path to the OS keyring (never log or return the key); `.env` fallback documented; UI shows only "configured".
2. **Projects**: use the existing `projects` table; project history, export, delete (confirmation + audit entry).
3. **Auth**: per-launch API token in addition to Host/Origin checks; UI obtains it safely; tests for rejection without it.
4. **PDF export**: ask the owner to choose WeasyPrint (needs system libraries) or browser print-to-PDF; implement the choice;
   test that the PDF is produced and contains the disclaimer.
5. **Migrations**: replace `create_all` + version row with Alembic; include an upgrade test from the current schema.
6. **Frontend**: resolve the 2 `npm audit` advisories (Vite/esbuild dev chain) via a Vite major upgrade; rebuild; re-smoke-test
   every screen (loading, progress, cancel, empty, failure, missing dependency states).
7. **CI**: GitHub Actions workflow running `pytest` on Python 3.12 (integration tests skipped in CI).
8. ASKCOS and LARC: evaluate licensing and model requirements only. Write findings in `docs/`; do not integrate.

## Phase 4: acceptance pass
Walk these checks and record results (pass / fail / untested, with evidence) in `reports/TEST_REPORT.md`:
1. Fresh install on this machine works, or each manual step is documented. 2. `doctor` reports missing backend/model/data accurately.
3. RDKit accepts benign structures and rejects malformed SMILES. 4. Exact InChIKey/CAS match, name-only possible match, no match,
conflicting records and unknown are all tested. 5. No-match is always labeled "not clearance". 6. Web lookup tests use mocked HTTP.
7. Search errors, rate limits, timeouts and no-network mode are handled. 8. Engine tests are integration-marked and run only with a
real install. 9. UI handles loading, progress, cancellation, empty results, failures and missing dependencies. 10. CSV/HTML/PDF
exports are tested and reproducible. 11. No external request occurs in local-only mode. 12. No route is labeled compliant if any
relevant compound is listed, unresolved, conflicting or unreviewed. 13. Full test report saved under `reports/`.
14. Final status summary separating implemented, tested, untested, unavailable.
Then build the release ZIP with `git archive --format=zip --prefix=retrosynth-VERSION/ -o ../retrosynth-VERSION.zip HEAD`.

## Working rules for this run
- Small commits; `pytest -q` and `npm run build` green before each. Push to `origin main` at the end of each phase.
- Update `AI_HANDOFF.md` (Change log + Error log) in the same commit as the work. Record every error with its exact text.
- Stop and ask the owner only for: the license confirmation in Phase 1, the PDF choice in Phase 3, a refused push, or anything that
  would send data off the machine. For everything else, decide, note the decision in the handoff file, and keep going.
- Do not weaken any rule in `.github/copilot-instructions.md`.

## Final response (required)
Exact repo path and last commit; install and launch commands; what works end to end; what was actually tested (machine, versions);
what still needs a download, API key, data review or expert verification; known limitations; paths to the ZIP and the test report.
