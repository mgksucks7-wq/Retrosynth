---
name: diagnose-no-routes
description: Find out why real AiZynthFinder searches return no reactions (aspirin unsolved), and fix it or document it
agent: agent
---

# Task: why do real searches produce no routes?

Read `.github/copilot-instructions.md`, `AI_HANDOFF.md` and `tests/fixtures/aizynth_4_4_1_aspirin_unsolved.json` first.

## Problem
Real AiZynthFinder 4.4.1 runs through this app return a one-node tree for aspirin (`CC(=O)Oc1ccccc1C(=O)O`) and ethanol:
`number_of_steps` 0, `policy_used_counts` empty, `profiling.expansion_calls` 1, `reactants_generations` 50, no reactions added.
Aspirin is a normal target and should expand. No useful route has ever been demonstrated. The cause is unknown. Do not guess; isolate it.

## Rules for this task
- Benign targets only: aspirin, ibuprofen `CC(C)Cc1ccc(cc1)C(C)C(=O)O`, paracetamol `CC(=O)Nc1ccc(O)cc1`.
- Never edit, move or commit the downloaded model/stock files. Work on **copies** of `config.yml` under a scratch folder.
- Ask the owner before re-downloading models (multi-GB). Do not weaken any rule in the instructions file.
- Never fake or hand-write a route. A fix is real only if the engine itself returns reactions.

## Steps (record every result, including failures, in the Error log of `AI_HANDOFF.md`)
1. **Baseline outside the app.** Write each target to a `.smi` file and run
   `micromamba run -n retrosynth aizynthcli --config ~/MolecularAI/models/aizynthfinder/config.yml --smiles FILE --output OUT.json.gz`.
   Print, per target: `is_solved`, `number_of_routes`, `number_of_steps`, `policy_used_counts`, `profiling`, and the terminal log.
2. **Compare with the app's per-job config.** Diff the original `config.yml` against the config the app writes in
   `~/MolecularAI/jobs/<id>/config.yml` (see `retro.build_job_config`). Check that paths, model/template pairing, `filter`,
   `stock` and `search` sections are unchanged apart from the limits. Re-run the same target with the app's copied config via the CLI.
3. **Branch on the result:**
   - CLI solves it but the app does not: the app's config handling is wrong. Fix `build_job_config`; add a regression test using a sanitized config shape.
   - CLI also fails: the problem is in the models/config. Test a copy of the config with the `filter` section removed, then with a larger
     `cutoff_number` / `cutoff_cumulative` in the expansion policy, and with `use_rdchiral` toggled. Change one thing at a time.
   - Check the template file and policy model belong together (same download, same column names). Verify file sizes and, if upstream
     publishes them, checksums.
4. **Read the engine log** (`--log_to_file` if needed) for template-application, filter or model-loading warnings.
5. If a configuration change makes real searches return reactions, apply it to the **app's defaults** only where it is a documented
   AiZynthFinder setting, explain why in `docs/`, and rerun the integration test.
6. If nothing works, stop and report what you eliminated and what the owner should try next (for example re-downloading the data,
   or asking upstream). Do not paper over it.

## Done when
- A real engine run on at least one benign target returns `number_of_steps` >= 1, or the owner has a written diagnosis of why it cannot.
- A trimmed real output (few KB, benign molecule) is saved under `tests/fixtures/` and a test parses it.
- `pytest -q` is green; `AI_HANDOFF.md` has a Change log row and Error log rows with exact error text; `docs/STATUS.md` and
  `reports/TEST_REPORT.md` state the true result.

## Final response
What the cause was (or the eliminated causes), the exact commands run, the before/after numbers, files changed, and what is still unverified.
