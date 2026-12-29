# AI handoff: read this first

> **INSTRUCTION TO ANY AI WORKING IN THIS REPO: keep this file current.**
> Update it in the same commit as your work, whenever any of these happen:
> 1. You change behavior, add/remove a feature, or change a rule-bearing file
>    (`screening.py`, `evidence.py`, `retro.py`, `reports.py`, `main.py` guards) -> add a row to **Change log** (section 10).
> 2. Something fails, errors, is blocked, or turns out to be wrong -> add a row to **Error log** (section 11)
>    with what you tried, the exact error, and the cause or status. Do not delete old rows; mark them `fixed` instead.
> 3. You verify or disprove something marked UNVERIFIED -> update sections 4 and 6 and the matching row.
> 4. You answer an open question -> move it from section 7 into the Change log.
> 5. Tests, status or limits change -> also update `docs/STATUS.md` and `reports/TEST_REPORT.md`.
> Rules: be accurate over flattering, mark unverified claims as unverified, never record secrets or API keys here,
> and never weaken section 2 (the safety and privacy rules) without the owner's explicit written approval.

Briefing for any AI assistant or engineer continuing this repository. It is meant to be accurate over
flattering. Where something is unverified, it says so.

## 1. What this project is
**Retrosynth**: a local-first (Pop!_OS / Ubuntu 24.04, x86_64) molecular research workstation.
RDKit structure validation, retrosynthesis search through AiZynthFinder, hazard/regulatory
screening against user-supplied source-attributed data, optional live evidence lookup, and HTML/CSV/JSON reports.
Original spec: the owner's "Master Build Prompt: Fully Functional Local Molecular AI Workstation"
(not stored in the repo; its requirements are summarized below).

Owner: GitHub `mgksucks7-wq`. Repo is **private** and must stay private.

Continuing the build? Use the ready-made prompt in `docs/CONTINUE_BUILD_PROMPT.md`. In VS Code with GitHub Copilot, run `/build-retrosynth`, `/diagnose-no-routes`, `/verify-route-display`, `/finish-retrosynth` or `/safety-audit` (`.github/prompts/`); standing rules are in `.github/copilot-instructions.md`.

## 2. Non-negotiable rules (from the spec)
1. **Screen and flag; keep route search independent of screening results.** Do not gate or steer
   searches based on findings, add precursor substitution, route ranking, or search objectives aimed
   at avoiding DEA or other controls.
2. "No exact match" must never read as safe / legal / unregulated / approved. It is always "not clearance".
3. Listed, possible, conflicting, unknown or unreviewed items block any "compliant" label.
   `screening.compliance_label` is the single place this is decided; tests enforce it.
4. Never ship invented regulatory entries. Only the fake rows in `data/templates/sample_nonregulatory_test_data.csv`
   (every row labeled SAMPLE TEST DATA, imported with the sample flag).
5. Never fabricate routes or mock success in production code. No engine/models = HTTP 503.
6. Privacy: local-only mode ON and external search OFF by default. No telemetry. Any external query
   must be previewed and confirmed. Never send project files or molecule lists to a search API.
7. Bind to 127.0.0.1 only. Subprocesses use argument arrays, never shell strings.
8. Use only aspirin (`CC(=O)Oc1ccccc1C(=O)O`), ibuprofen (`CC(C)Cc1ccc(cc1)C(C)C(=O)O`),
   paracetamol (`CC(=O)Nc1ccc(O)cc1`), and ethanol (`CCO`) as test/demo targets.
9. Be honest in status docs: implemented vs tested vs untested vs unavailable.

## 3. Layout
```
backend/app/
  config.py          Settings; data lives in ~/MolecularAI (override RETROSYNTH_HOME)
  chem.py            RDKit validation; normalization is REPORTED, not applied
  db.py              SQLAlchemy models (SQLite); schema_meta version row; audit_log
  screening.py       Match logic, statuses, compliance_label
  reference_data.py  CSV/JSON import, provenance validation, snapshots, rollback (deactivate)
  evidence.py        Brave Search adapter: guards, confirm, rate limit, cache, domain allowlist
  name_resolver.py  Local OPSIN name-to-SMILES conversion; no network calls
  retro.py           AiZynthFinder adapter: diagnostics, JobRunner (subprocess, cancel, timeout, user starter stock)
  reports.py         HTML (Jinja2, autoescape), CSV, and JSON report data
  main.py            FastAPI app, Host/Origin checks, all /api routes
frontend/            React + TS + Vite single-page UI (builds to frontend/dist, served by FastAPI)
tests/               pytest (104 passed, 1 skipped in the current test environment; see reports/TEST_REPORT.md)
scripts/             install, download_models, doctor, launch, clickable desktop entry, uninstall, freeze
docs/                ADR-001, STATUS, INSTALL, TROUBLESHOOTING, LICENSES, EVIDENCE
reports/             TEST_REPORT.md
```
Run tests: `pip install -r requirements-dev.txt && pytest`. Dev server: `python -m uvicorn backend.app.main:create_app --factory --port 8765`.

## 4. State as of 2026-12-29
Verified on Pop!_OS 24.04 with Python 3.12.16 and AiZynthFinder 4.4.1. The official public model/stock files are
installed locally (about 754 MB); the AiZynthFinder code is MIT, but separate model/stock licensing could not be
verified and those assets must not be redistributed. The one-node/no-reaction bug was isolated to YAML key sorting:
`yaml.safe_dump` sorted `expansion` alphabetically, moving `ringbreaker` ahead of `uspto`; AiZynthFinder CLI
selects the first configured expansion policy when no `--policy` is supplied. `build_job_config` now serializes
with `sort_keys=False`. Direct CLI with the original config solved aspirin in 1 step (46 routes, `uspto` used 63
times). A sorted-config reproduction returned aspirin unsolved with 0 steps, empty policy counts, one expansion
call, and 50 generated reactants. With the corrected app config, direct CLI solved ibuprofen in 3 steps; an
isolated browser search also completed with 3 steps, 746 routes, and a displayed 3-reaction tree. Post-fix direct CLI runs from the installed config solved
ethanol and paracetamol in 1 step each, selecting `uspto`. An isolated `JobRunner` run through the app adapter
solved aspirin in 1 step (46 routes) and ibuprofen in 3 steps (742 routes); both returned parsed trees and used
`uspto`. These are actual engine outputs, not independently validated chemistry. The UI screened the molecules present across its 8
displayed routes (14 unique compounds); with no reference records, each was UNKNOWN / Not clearance and the UI
disclosed that unlisted reagents/solvents were not screened. Project save/history reopen and HTML/CSV/JSON report
requests (all HTTP 200) were exercised in the same local browser. A real integration search and process-group
cancellation test pass.

The retrosynthesis screen accepts a target alone or with optional available chemicals pasted/imported as
line-separated SMILES. When supplied, those entries are validated and converted to a per-job InChIKey stock used
instead of the configured catalog; when omitted, the configured stock is used. The generated stock file has
user-only permissions. The current lock pins PyArrow 19.0.1 for compatibility with NumPy 1.26.4. See
`docs/STATUS.md` and `reports/TEST_REPORT.md`. Target name conversion is available through local OPSIN 2.10.0,
installed outside the repository with a verified SHA-256 checksum. Retrosynthesis automatically resolves valid
local names such as ethanol when submitted directly; unsupported names return a clear error. No name is sent over
the network. The older ethanol one-node result predates the policy-order fix; post-fix direct CLI runs solved ethanol
and paracetamol in 1 step each, but those two targets have not been separately searched through the app UI. The
existing production database was backed up and migrated to schema version 2 with
Alembic; all 5 jobs were preserved, and it still contains no projects or reference records. The backup is
`/home/johnapple/MolecularAI/retrosynth.pre-migration-20261229T224556.756052Z.sqlite3`.

**Not done:**
- In-place database restore, corruption recovery, and interrupted-update recovery. The manual CLI can copy a verified backup to a new file without touching the live database.
- ASKCOS / LARC integration (not evaluated). Graph library for routes (UI uses a nested list).
- Project JSON import restores validated molecules into a new project; an isolated browser test imported ethanol and confirmed the saved search entry was not recreated. The native file-picker interaction and export-to-file/import round trip remain unverified.
- GitHub Actions workflow has been added but not observed running on GitHub; the acceptance table and source-only ZIP exist, but the release remains NOT READY because documented acceptance gaps remain.
- Local LLM, in-place database restore, identity lookup by CAS, and live research evidence linked to reports.

**Still not verified end-to-end:**
- Full environment removal by `uninstall.sh` (only its safe cancellation path was exercised).
- Independent chemistry validation of the engine-generated route; all three displayed reaction classifications were
  `0.0 Unrecognized`. Ethanol/paracetamol post-fix results are direct CLI only; their app UI search flows remain untested.

## 5. Things that did NOT work / errors hit (so you do not repeat them)
| What happened | Cause / status |
|---|---|
| `gh` and GitHub token invalid; `gh api user` returned "No linked GitHub account" | Session token was not linked to the owner's GitHub. Fixed later when the owner connected the Claude GitHub App. |
| `mcp__github__create_repository` -> 403 "Resource not accessible by integration" | The integration cannot create repos. The owner created the repo manually. |
| `add_repo` -> "link your GitHub account", then "repository not found" | GitHub App not yet granted access to the repo. Worked after the owner added it under the app's repository access. |
| Repo name case: owner made `Retrosynth`; tooling resolved `retrosynth` | GitHub treats names case-insensitively; pushes print "This repository moved" (harmless). |
| `git clone` warning "empty repository" | Expected for the first push; `git push -u origin main` created the branch. |
| Session hit a usage limit mid-build (resets ~5:10pm ET) | Work resumed after reset; nothing was lost. |
| UI smoke test timed out waiting for the UNKNOWN badge | Test bug: Playwright `has-text('Screen')` matched the "Screening" nav button. Fixed with `text-is('Screen')`. The app was fine. |
| Browser console shows a 503 on the retrosynthesis page when nothing is installed | Intended behavior (refuses instead of faking routes), not a bug. |
| WebFetch of AiZynthFinder docs: first attempt rate-limited; the config page did **not** describe `download_public_data` or the `config.yml` it writes | fixed/verified; the real config uses `expansion.uspto`, `expansion.ringbreaker`, `filter.uspto`, and `stock.zinc`; path detection and job config handling were tested against it. |
| System Python here is 3.13 | AiZynthFinder 4.4.1 supports only Python 3.10-3.12, so it could not be installed under the system interpreter. The app environment now uses Python 3.12 (`environment.yml`). |
| First live search produced a one-node unsolved tree even though the configured stock file existed | Root cause fixed: default `yaml.safe_dump` sorted expansion policies so `ringbreaker` became first; AiZynthFinder CLI then selected it by default. `build_job_config` now preserves the source order with `sort_keys=False`; configured stocks are also passed with `--stocks`. Direct CLI and app UI now produce real solved aspirin and 3-step ibuprofen output. Route chemistry still requires expert validation. |

## 6. Verified upstream facts (retrieved 2026-12, re-check before relying)
- AiZynthFinder 4.4.1 (Dec 9, 2025), MIT license, Python >=3.10,<3.13, `pip install aizynthfinder[all]`.
- `download_public_data <folder>` fetches stock + expansion policy (+ optional filter) and writes `config.yml`.
- `aizynthcli --config C --smiles S --output O --nproc N`; `--smiles` may be a string or a file. Default output
  `output.json.gz`, readable with `pd.read_json(..., orient="table")`; columns include `target`, `is_solved`,
  `number_of_routes`, `top_score`, `search_time`, `trees`.
- Search limits come from the config `search:` section: `iteration_limit` (100), `time_limit` (120 s),
  `return_first`, `max_transforms` (6). The adapter copies the config per job, overrides only these, and passes
  configured stock names with `--stocks`. It also resolves file paths and preserves expansion-policy insertion
  order because the CLI defaults to the first policy.
- The public model/stock data have their own license terms. Check before redistributing.
- Brave Search API: documented endpoint used in `evidence.py`; plans, limits and cost are the provider's.
  Not exercised against the real service.

## 7. Open questions for the owner
1. Should reagents/solvents from route output be screened too? The engine output may not list them. Reports
   currently state that unlisted reagents were not screened.
2. Which official sources will the owner import as reference data (and in what format)? None ship by default.
3. Is the owner fine with the Brave provider, or do they prefer another documented API?
4. PDF implementation choice resolved: use browser print-to-PDF (no extra runtime/system dependencies). The UI presents the HTML report in a print dialog; direct API `format=pdf` remains unsupported.

## 8. Suggested next steps (in order)
1. Verify model/stock license terms before any redistribution; assets are already downloaded locally and excluded from Git.
2. Obtain independent chemistry review of actual engine-generated routes; do not infer chemical validity from `is_solved`.
3. Project JSON import is implemented and API/browser-tested; a complete export-to-file/import round trip and on-disk browser download capture remain unverified.
4. Use the existing Alembic migration framework for future persisted-schema changes.
5. Evaluate ASKCOS/LARC licensing and model requirements without integrating until approved.
6. Keep `docs/STATUS.md` and `reports/TEST_REPORT.md` truthful after each change.

## 9. Conventions
Commit messages end with the attribution lines the session provides. Do not commit `.env`, keys, `*.sqlite3`,
or `frontend/dist`. Add a test for any change to screening, privacy guards or report wording.

## 10. Change log (append newest at the bottom; one row per change)
| Date | Author (AI/model or human) | Change | Files | Tests run / result |
|---|---|---|---|---|
| 2026-12-28 | Claude Sonnet 5.5 | Initial backend, screening, evidence adapter, reports, AiZynthFinder adapter, React UI, scripts, docs | all | pytest 50 passed, 1 skipped; UI smoke test passed |
| 2026-12-28 | Claude Sonnet 5.5 | Added this handoff file and its maintenance rules | AI_HANDOFF.md, README.md | none (docs only) |
| 2026-12-28 | Copilot (GPT-5.2) | Fixed the dependency resolver conflict by constraining RDKit to the range required by AiZynthFinder 4.4.1; generated the exact lock | requirements.txt, requirements.lock | dependency install passed; pytest 50 passed, 1 skipped; API smoke passed |
| 2026-12-28 | Claude Sonnet 5.5 | Aligned the app environment to Python 3.12 (was 3.11) so it matches requirements.lock, which was built on 3.12.3. Reviewed the Copilot commits: RDKit pin for AiZynthFinder 4.4.1 was my error (I wrote rdkit>=2024.3 without checking). | scripts/install.sh, environment.yml, docs/ADR-001-architecture.md, docs/INSTALL.md, README.md, AI_HANDOFF.md | pytest 50 passed, 1 skipped (sandbox, rdkit 2026.9, not the pinned 2023.9.6); install.sh syntax check only, NOT run |
| 2026-12-28 | Copilot (GPT-5.2) | Aligned installer/docs with Python 3.12, made the lock portable and index-compatible, fixed config path detection, and built the UI | scripts, requirements.lock, backend/app/retro.py, tests, docs, frontend build | fresh lock install passed; 49 passed, 2 skipped; Pop!_OS install, doctor, pip check, frontend/API smoke passed |
| 2026-12-29 | Claude Sonnet 5.5 | Reviewed commit 29182c3 (Copilot): installer/lock/config-path fixes verified by the owner's machine run. Added a continuation prompt for other AIs. | docs/CONTINUE_BUILD_PROMPT.md, AI_HANDOFF.md | pytest 50 passed, 1 skipped in my sandbox (not the owner's machine); docs only |
| 2026-12-29 | Claude Sonnet 5.5 | Added GitHub Copilot (VS Code) files: standing instructions and a `/build-retrosynth` agent prompt covering all remaining phases. File formats checked against current VS Code/GitHub docs; not yet run in Copilot. | .github/copilot-instructions.md, .github/prompts/build-retrosynth.prompt.md, AI_HANDOFF.md | docs only; pytest unchanged |
| 2026-12-29 | Copilot (Copilot SDK in VS Code) | Added active stock selection, route screening/report API and UI status filter, PyArrow compatibility, OS keyring writes, browser print-to-PDF, per-launch API token, patched Vite tooling, and Python 3.12 CI; updated status records. | backend/app, frontend, requirements.txt, requirements.lock, tests, docs, .github/workflows/ci.yml, AI_HANDOFF.md | pytest 63 passed, 1 skipped; live engine integration 1 passed; isolated lock install/pip check passed; browser showed live unsolved aspirin tree and filtered route-compound status; frontend build/audit passed |
| 2026-12-29 | Copilot (Copilot SDK in VS Code) | Added a target-first workflow with optional available-stock entry/import, per-job user-only AiZynthFinder stock when supplied, and text/status filters for result compounds; incomplete trees are labeled accurately. | backend/app/main.py, backend/app/retro.py, frontend/src/App.tsx, tests, docs | pytest 65 passed, 1 skipped; live search/cancellation/custom-stock integration passed; frontend build passed; browser paste/search and compound filtering exercised. File upload itself was not manually tested; the benign UI search remained unsolved. |
| 2026-12-29 | Copilot (Copilot SDK in VS Code) | Added offline OPSIN name-to-SMILES conversion for the target input, checksum-pinned installation, and an aspirin alias; chemical text stays local. | backend/app/name_resolver.py, backend/app/main.py, backend/app/config.py, frontend/src/App.tsx, scripts, tests, docs | pytest 71 passed, 1 skipped; local API and UI resolved ethanol and aspirin to RDKit-valid structures; frontend build passed. |
| 2026-12-29 | Copilot (Copilot SDK in VS Code) | Added saved-molecule projects with linked retrosynthesis history and backward-compatible v1-to-v2 SQLite migration, project JSON export, safe deletion, reliable browser downloads, explicit engine startup errors, and target-in-stock explanation; corrected stale guidance and doctor OPSIN override handling. | backend/app/db.py, backend/app/main.py, backend/app/retro.py, frontend/src/App.tsx, scripts/doctor.sh, tests, README.md, docs, reports | pytest 75 passed, 1 skipped; frontend build, real engine integration, and local launch passed; browser project create/save, SMI inventory import, and search-history reopen worked; a real search correctly explained that acetic acid was already in zinc stock but no precursor route was returned. |
| 2026-12-29 | Copilot (Copilot SDK in VS Code) | Retrosynthesis now automatically tries offline OPSIN when a target is not valid SMILES, so supported plaintext names can be submitted directly; documented why the local ethanol search remains unsolved. | backend/app/main.py, tests/test_evidence_api_reports.py, docs, reports | pytest 76 passed, 1 skipped; frontend build passed; live browser submission of `ethanol` resolved locally to CCO and returned the engine's unsolved target-only result without claiming a route. |
| 2026-12-29 | Claude Sonnet 5.5 | Reviewed owner's QA export ZIP and commits fe9ffe8/147c609 (76 passed, 1 skipped in my sandbox). Real searches for ethanol and aspirin return one-node trees with no reactions; aspirin unsolved is suspicious and unexplained. Added Copilot prompts: /diagnose-no-routes, /verify-route-display, /finish-retrosynth, /safety-audit. Prompts not yet run. | .github/prompts/*.prompt.md, AI_HANDOFF.md | docs only |
| 2026-12-29 | Copilot (Copilot SDK in VS Code) | Completed the first full audit pass: expanded supported hazard categories, validated reference JSON/URLs/InChIKeys, attached dataset label/hash to findings and HTML/CSV/JSON reports, added JSON report export, audited project deletion, and corrected the route-screen punctuation. | backend/app/screening.py, backend/app/reference_data.py, backend/app/reports.py, backend/app/main.py, frontend/src/App.tsx, tests, docs, QA | Final test totals and audit evidence are recorded in `QA/TEST_RESULTS.md`; useful synthesis route, official datasets, direct PDF output, and research-to-report linkage remain unavailable or unverified. |
| 2026-12-29 | Copilot (Copilot SDK in VS Code) | Added a per-user clickable app-menu/Desktop launcher that reuses a local server or starts Retrosynth and opens the browser; installer adds it and uninstaller removes only managed entries. | scripts/open_app.py, scripts/install_desktop_entry.py, scripts/install.sh, scripts/uninstall.sh, tests, docs | Launcher tests pass; generated desktop entries pass `desktop-file-validate`; full backend suite rechecked. |
| 2026-12-29 | Copilot (Copilot SDK in VS Code) | Reviewed the supplied ZIP and read-only production database; automatically label uploaded records as SAMPLE when explicit synthetic-data markers or reserved `.invalid` source domains are present, and show import warnings in the UI. | backend/app/reference_data.py, frontend/src/App.tsx, tests/test_chem_and_screening.py, AI_HANDOFF.md | 95 passed, 1 skipped; frontend build passed. |
| 2026-12-29 | Copilot (Copilot SDK in VS Code) | Preserved AiZynthFinder expansion-policy order in copied job configs; captured and rendered a real solved ibuprofen tree; made route search independent of screening results per the owner's current written rule while retaining separate LISTED/Not clearance screening. | backend/app/retro.py, backend/app/main.py, tests, tests/fixtures/aizynth_4_4_1_ibuprofen_solved.json, docs, reports, AI_HANDOFF.md | Targeted parser/screening tests passed; full-suite and frontend build results are recorded in reports/TEST_REPORT.md. Direct CLI aspirin solved in 1 step; corrected app UI ibuprofen solved in 3 steps. |
| 2026-12-29 | Copilot (Copilot SDK in VS Code) | Replaced the manual SQLite version bump with Alembic revisions, automatic owner-only pre-migration SQLite backups, and v1-to-current/fresh-database upgrade tests; backed up and migrated the existing production DB without losing its 5 jobs. | backend/app/db.py, migrations/, requirements.txt, tests/test_db_migrations.py, docs, AI_HANDOFF.md | Migration tests passed; full-suite result is recorded in reports/TEST_REPORT.md. Production backup retained at `/home/johnapple/MolecularAI/retrosynth.pre-migration-20261229T224556.756052Z.sqlite3`. |
| 2026-12-29 | Copilot (Copilot SDK in VS Code) | Capped molecule and reference uploads at 20 MiB by reading at most one byte over the limit; recorded the latest backend and frontend verification. | backend/app/main.py, tests/test_evidence_api_reports.py, AI_HANDOFF.md, docs, reports, QA | pytest 98 passed, 1 skipped; frontend TypeScript check and Vite build passed with the existing Node 20 Micromamba environment. |
| 2026-12-29 | Copilot (Copilot SDK in VS Code) | Saved a machine-specific inventory of repository, runtime, data, model, QA-output, and launcher paths, distinguishing generated/temporary files and noting the release ZIP is not yet created. | docs/LOCAL_PATHS.md, AI_HANDOFF.md | Documentation-only update. |
| 2026-12-29 | Copilot (Copilot SDK in VS Code) | Corrected Host-header parsing so bracketed foreign hosts and malformed Origin values are rejected; added regression coverage and recorded source-based safety findings. | backend/app/main.py, tests/test_evidence_api_reports.py, reports/SAFETY_AUDIT.md, AI_HANDOFF.md | Focused Host/Origin regression passed; full-suite result is recorded in reports/TEST_REPORT.md. |
| 2026-12-29 | Copilot (Copilot SDK in VS Code) | Replaced generic license notes with installed/lockfile package metadata and added the requested 14-criterion acceptance table with explicit evidence and limitations. | docs/LICENSES.md, reports/ACCEPTANCE.md, AI_HANDOFF.md | Documentation-only update; full backend and frontend results are recorded in reports/TEST_REPORT.md. |
| 2026-12-29 | Copilot (Copilot SDK in VS Code) | Generated and checked the source-only `retrosynth-0.2.0.zip` from committed HEAD; documented the archive location and excluded asset classes. | reports/ACCEPTANCE.md, docs/LOCAL_PATHS.md, docs/STATUS.md, AI_HANDOFF.md | Archive includes acceptance/license/safety reports and excludes DB, model, secret-key, and frontend build entries. |
| 2026-12-29 | Copilot (Copilot SDK in VS Code) | Added manual SQLite backup and restore-to-new-file CLI options using the online backup API, restrictive file permissions, integrity checks, and no-overwrite semantics; reused the helper for migration backups. | backend/app/db.py, scripts/backup_database.py, tests/test_db_backup.py, docs, QA, AI_HANDOFF.md | Focused backup/migration tests: 6 passed; full backend: 102 passed, 1 skipped; frontend build passed. No production backup or restore was performed by the CLI. |
| 2026-12-29 | Copilot (Copilot SDK in VS Code) | Added bounded, validated project JSON import that restores molecule records atomically and explicitly reports that search history is not recreated; exposed it in the molecule workspace. | backend/app/main.py, frontend/src/App.tsx, tests/test_evidence_api_reports.py, docs, QA, AI_HANDOFF.md | Project import regressions passed; latest full-suite and frontend results are recorded in reports/TEST_REPORT.md. |
| 2026-12-29 | Copilot (Copilot SDK in VS Code) | Verified project JSON import in an isolated browser session using a benign ethanol record; confirmed the new project, molecule row, and explicit search-history omission message. | frontend/src/App.tsx, backend/app/main.py, docs, QA, AI_HANDOFF.md | Browser-driven import request returned HTTP 200 and displayed the expected project/compound. The temporary database and servers were removed/stopped; native file-picker and export/download round-trip remain unverified. |
| 2026-12-29 | Copilot (Copilot SDK in VS Code) | Re-ran direct AiZynthFinder 4.4.1 searches after the policy-order repair for benign ethanol and paracetamol using the installed model/config. | `micromamba run -n retrosynth aizynthcli --config ~/MolecularAI/models/aizynthfinder/config.yml --smiles TARGET.smi --output OUT.json.gz` | Ethanol: solved, 1 step, 11 routes, `uspto` 14 times; paracetamol: solved, 1 step, 46 routes, `uspto` 73 times. Configured app engine/cancellation integration also passed (1 passed, 8 deselected); chemistry remains independently unvalidated. |
| 2026-12-29 | Copilot (Copilot SDK in VS Code) | Ran approved benign aspirin and ibuprofen through the real `JobRunner` adapter using an isolated temporary home/database. | Isolated Python `JobRunner.start` with local AiZynthFinder 4.4.1 models and `config.yml`; temporary database removed on exit | Aspirin: solved, 1 step, 46 routes, 100 iterations, 2.57 s. Ibuprofen: solved, 3 steps, 742 routes, 500 iterations, 40.25 s. App parser returned 12 and 8 route trees respectively; no model output was independently chemistry-validated. |
| 2026-12-29 | Copilot (Copilot SDK in VS Code) | Exercised the safety screen using only permitted aspirin/ethanol structures and filtered rows from the existing synthetic sample CSV in a temporary database. | Existing `SAMPLE` records only; no external source or production database | Aspirin matched 1 sample row as LISTED; ethanol matched 2 sample rows as CONFLICTING; combined label was FLAGGED. The importer labeled the snapshot SAMPLE. This does not verify real restricted-chemical coverage. |

## 11. Error log (append newest at the bottom; never delete, mark `fixed`)
| Date | Author | What you tried | Exact error / symptom | Cause / status |
|---|---|---|---|---|
| 2026-12-28 | Claude Sonnet 5.5 | See section 5 for the errors from the initial build | - | Copy new entries here going forward |
| 2026-12-28 | Copilot (GPT-5.2) | `pip install -r requirements-dev.txt` in a new Python 3.12 virtualenv | `ResolutionImpossible: aizynthfinder 4.4.1 requires rdkit>=2023.9.1,<2024.0.0; requirements.txt requested rdkit>=2024.3` | fixed; dependency range aligned in requirements.txt |
| 2026-12-28 | Copilot (GPT-5.2) | `pip install -r requirements.lock` in the user's Python 3.11 app environment | `Could not find a version that satisfies the requirement rpds-py==2026.12.2` | fixed; installer now targets Python 3.12 and lock pins available `rpds-py==2026.9.1` |
| 2026-12-28 | Copilot (GPT-5.2) | Install generated lock from Python 3.11 Micromamba environment | `OSError: [Errno 2] No such file or directory: '/home/conda/feedstock_root/build_artifacts/bld/rattler-build_packaging_hc364b38_1795582404/work'` | fixed; `scripts/freeze.sh` uses `pip list --format=freeze` to avoid local Conda build URLs |
| 2026-12-28 | Copilot (GPT-5.2) | Run tests after installing AiZynthFinder | `test_missing_model_file_detected` expected diagnostics to reject missing model/stock paths, but diagnostics reported `ready=True` | fixed; diagnostics and copied job configs handle bare model/stock paths; regression test asserts all four missing files |
| 2026-12-28 | Copilot (GPT-5.2) | `git push` to `origin/main` | `remote: Permission to mgksucks7-wq/retrosynth.git denied to johnnyboysksks; HTTP 403` | fixed; subsequent push succeeded |
| 2026-12-28 | Copilot (GPT-5.2) | Inspect installed AiZynthFinder version with `aizynthfinder.__version__` | `AttributeError: module 'aizynthfinder' has no attribute '__version__'` | fixed; use `importlib.metadata.version("aizynthfinder")` |
| 2026-12-28 | Copilot (GPT-5.2) | `micromamba create -p /tmp/retrosynth-node20 nodejs=20 npm` | `Could not solve for environment specs: npm =* * does not exist` | fixed; conda-forge's Node.js package already includes npm |
| 2026-12-28 | Copilot (GPT-5.2) | `npm audit --prefix frontend` | `2 vulnerabilities (1 moderate, 1 critical)` in Vite/esbuild build tooling | fixed by upgrading to Vite 7 and compatible React plugin; full audit now reports 0 vulnerabilities |
| 2026-12-29 | Copilot (Copilot SDK in VS Code) | First live search through `JobRunner` with available stock files | Engine output contained only the root target (`is_solved=false`, `number_of_steps=0`) and the CLI invocation did not select a stock | fixed activation cause by passing configured names through `--stocks`; an aspirin synthesis route remains unverified. |
| 2026-12-29 | Copilot (Copilot SDK in VS Code) | `micromamba run -n retrosynth python -m pytest ...` | `/home/johnapple/micromamba/envs/retrosynth/bin/python: No module named pytest` | pytest is development-only; tests run through repository `.venv` with engine path/config supplied for integration. |
| 2026-12-29 | Copilot (Copilot SDK in VS Code) | `npm run build --prefix frontend` | `/bin/bash: line 1: npm: command not found` | host PATH has no npm; frontend build passed with the existing Node 20 Micromamba environment. |
| 2026-12-29 | Copilot (Copilot SDK in VS Code) | Initial live integration assertion expected a stock target to be `is_solved=true` | `assert False is True` | expectation was invalid for an arbitrary target: AiZynthFinder reports stock availability separately and may still return an unsolved tree. Test now verifies selected-stock metadata, not fabricated route success. |
| 2026-12-29 | Copilot (Copilot SDK in VS Code) | Clean-lock check through Micromamba initially reported packages already satisfied from `/home/johnapple/.local/lib/python3.12/site-packages` | Environment inherited user-site packages, so it was not isolated | reran in `/tmp/retrosynth-lock-venv2`; all locked packages installed and `pip check` passed with no broken requirements |
| 2026-12-29 | Copilot (Copilot SDK in VS Code) | Test attempted to send a non-ASCII bearer token through HTTPX | `UnicodeEncodeError: 'ascii' codec can't encode character '\\U0001f512' in position 7: ordinal not in range(128)` | test input was invalid for HTTP headers; removed the non-ASCII case and retained byte-based constant-time token comparison |
| 2026-12-29 | Copilot (Copilot SDK in VS Code) | `micromamba run -n node20 npm run build --prefix frontend` | `critical libmamba The given prefix does not exist: "/home/johnapple/micromamba/envs/node20"` | fixed; Node 20 environment is at `/tmp/retrosynth-node20`; build passed using `micromamba run -p /tmp/retrosynth-node20 ...` |
| 2026-12-29 | Copilot (Copilot SDK in VS Code) | Looked up OPSIN release using the assumed GitHub tag `2.10.0` | GitHub API returned HTTP 404 | fixed; actual release tag is `opsin-2.10.0`; its jar asset and published SHA-256 were verified before installation. |
| 2026-12-29 | Copilot (Copilot SDK in VS Code) | First browser attempt to export the new JSON format against the already-running isolated QA server | `400 Bad Request: format must be html or csv (PDF is not implemented)` | stale server process had loaded pre-change code; restarted that isolated worker against the same preserved test data, then confirmed the JSON endpoint returned 200 and created a browser blob download link. |
| 2026-12-29 | Copilot (Copilot SDK in VS Code) | `git pull --ff-only origin main` | `error: Your local changes to the following files would be overwritten by merge: AI_HANDOFF.md`<br>`Please commit your changes or stash them before you merge.`<br>`Aborting` | local tracked audit changes blocked the pull; preserving them in a tested commit before retrying. |
| 2026-12-29 | Copilot (Copilot SDK in VS Code) | First focused regression run after adding the synthetic-marker test | `NameError: name 'SAMPLE' is not defined` | fixed by importing the shared test fixture from `conftest.py`. |
| 2026-12-29 | Copilot (Copilot SDK in VS Code) | Synthetic-marker regression initially expected a non-conflicting status | `AssertionError: assert 'conflicting_records' == 'listed'` | fixed test expectation: the fixture intentionally contains two conflicting ethanol records; both now must be marked sample. |
| 2026-12-29 | Copilot (Copilot SDK in VS Code) | Read-only inspection of production job 1's saved engine log | `ImportError: pyarrow requires NumPy 2.0 or newer, found 1.26.4` | historical job startup failure. Current `retrosynth` environment uses PyArrow 19.0.1 with NumPy 1.26.4; both imports and `pip check` pass. |
| 2026-12-29 | Copilot (Copilot SDK in VS Code) | Initial host-PATH probes for Python, Micromamba, Node.js, and engine Python | `/bin/bash: line 1: python: command not found`<br>`/home/johnapple/micromamba/bin/micromamba: No such file or directory`<br>`/usr/bin/env: ‘node’: No such file or directory`<br>`/bin/bash: line 1: /home/johnapple/.venv/bin/python: No such file or directory` | command paths corrected to repository `.venv`, `/home/johnapple/.local/bin/micromamba`, and `/tmp/retrosynth-node20`; build and tests pass. |
| 2026-12-29 | Copilot (Copilot SDK in VS Code) | `git diff --cached --check` | `QA/FINAL_ACCEPTANCE_REPORT.md:3: trailing whitespace.` | fixed by removing trailing spaces from the generated report. |
| 2026-12-29 | Copilot (Copilot SDK in VS Code) | `git pull origin main` | `fatal: Need to specify how to reconcile divergent branches.` | fixed by choosing a non-rewriting merge explicitly with `git pull --no-rebase origin main`. |
| 2026-12-29 | Copilot (Copilot SDK in VS Code) | `git pull --no-rebase origin main` | `CONFLICT (content): Merge conflict in AI_HANDOFF.md`<br>`Automatic merge failed; fix conflicts and then commit the result.` | merging concurrent changelog additions; resolved by retaining both the fetched Claude prompt entry and local audit entries. |
| 2026-12-29 | Copilot (Copilot SDK in VS Code) | Review Host-header parsing with a bracketed foreign hostname | Any Host value beginning with `[` was treated as `[::1]`, so a bracketed foreign hostname could pass the local Host allowlist. | Fixed by parsing the hostname with `urlparse` and rejecting malformed values; added foreign-bracket and valid-loopback IPv6 regressions. |
| 2026-12-29 | Copilot (Copilot SDK in VS Code) | Reproduced the pre-fix job-config policy order with a YAML dump that sorts keys | `is_solved=false`, `number_of_routes=1`, `number_of_steps=0`, `policy_used_counts={}`, `profiling={expansion_calls: 1, iterations: 500, reactants_generations: 50}` | Fixed in `build_job_config` by preserving insertion order; the corrected app config selects `uspto` and solved aspirin/ibuprofen runs were observed. |
| 2026-12-29 | Copilot (Copilot SDK in VS Code) | `micromamba run -n retrosynth pytest -q tests/test_retro_integration.py tests/test_route_screening.py` | `/tmp/mambafa5x5zhbijs: line 5: exec: pytest: not found` | The engine environment intentionally lacks development-only pytest. Re-ran with repository `./.venv/bin/pytest`; targeted route tests passed. |
| 2026-12-29 | Copilot (Copilot SDK in VS Code) | Browser `clickElement` attempts on navigation/disclosure controls | `locator.click: Timeout 10000ms exceeded` while waiting for the element to be visible, enabled and stable | Browser harness stability timeout; the same controls were activated with Playwright forced clicks and the UI workflows completed. |
| 2026-12-29 | Copilot (Copilot SDK in VS Code) | Review route-start API against the owner's current independence rule | Existing behavior returned `403 Target has an exact match in active hazard/regulatory reference data; route generation is blocked. Screening and reporting remain available.` | Removed the screening-dependent gate; a regression test verifies a LISTED screening result remains visible while route-start proceeds independently. |
| 2026-12-29 | Copilot (Copilot SDK in VS Code) | First Alembic v1-to-v2 migration test using `op.add_column` with a foreign key | `NotImplementedError: No support for ALTER of constraints in SQLite dialect. Please refer to the batch mode feature which allows for SQLite migrations using a copy-and-move strategy.` | Fixed using `op.batch_alter_table(..., recreate="always")`; migration test rerun. |
| 2026-12-29 | Copilot (Copilot SDK in VS Code) | Retried the Alembic SQLite migration using batch mode with an unnamed foreign key | `ValueError: Constraint must have a name` | Fixed by naming the foreign key constraint; migration and backup tests pass. |
| 2026-12-29 | Copilot (Copilot SDK in VS Code) | `./.venv/bin/python -c 'import pyarrow'` | `ImportError: pyarrow requires NumPy 2.0 or newer, found 1.26.4` | Open environment mismatch: repository `.venv` has PyArrow 27.0.0, while the lock and AiZynthFinder environment use PyArrow 19.0.1. The full pytest suite passes; actual engine integration uses the compatible Micromamba environment. No package installation was performed. |
| 2026-12-29 | Copilot (Copilot SDK in VS Code) | Initial release archive verification command used host `python` | `/bin/bash: line 1: python: command not found` | The source ZIP was created successfully; verification rerun with `./.venv/bin/python` passed. Host PATH does not include a `python` executable. |
| 2026-12-29 | Copilot (Copilot SDK in VS Code) | Patch attempt to update QA backup/restore wording | `Failed to find expected lines in /home/johnapple/retroisythn/retrosynth/QA/TEST_RESULTS.md` | The file's exact sentence differed from the patch context; inspected the relevant lines and applied a narrower edit. |
| 2026-12-29 | Copilot (Copilot SDK in VS Code) | Follow-up patch using a stale PyArrow test-count context | `Failed to find expected lines in /home/johnapple/retroisythn/retrosynth/reports/TEST_REPORT.md` | The report already contained the updated 101-test count; no source change was lost. |
| 2026-12-29 | Copilot (Copilot SDK in VS Code) | Read final AI_HANDOFF error-log lines using an out-of-range view | `Invalid view_range: start line (228) is beyond the end of the file. The file has 223 lines.` | Corrected by reading the file's actual final line range. |
| 2026-12-29 | Copilot (Copilot SDK in VS Code) | Patch attempt to revise the QA test-results limitation wording | `Failed to find expected lines in /home/johnapple/retroisythn/retrosynth/QA/TEST_RESULTS.md:` | The phrase differed slightly from the assumed context; reread the exact paragraph and applied a narrower edit. |
| 2026-12-29 | Copilot (Copilot SDK in VS Code) | Follow-up documentation patch used the prior test count | `Failed to find expected lines in /home/johnapple/retroisythn/retrosynth/reports/TEST_REPORT.md: Backend: \`./.venv/bin/pytest -q\` -> **98 passed, 1 skipped**` | The report had already been updated to 101 passed; no changes were lost. |

| 2026-12-29 | Copilot (Copilot SDK in VS Code) | First attempt to insert project import tests into the project-lifecycle test | `Failed to find expected lines in /home/johnapple/retroisythn/retrosynth/tests/test_evidence_api_reports.py:` | The assumed assertions differed from the actual lifecycle test; re-read its end and inserted at the correct boundary. |
| 2026-12-29 | Copilot (Copilot SDK in VS Code) | Attempt to append the project-test patch failure to the handoff log | `Failed to find expected lines in /home/johnapple/retroisythn/retrosynth/AI_HANDOFF.md:` | Context included rows not present in the file; inspected the actual final rows and retried with exact context. |
| 2026-12-29 | Copilot (Copilot SDK in VS Code) | Second attempt to append the project-test patch failure using an incorrect preceding row | `Failed to find expected lines in /home/johnapple/retroisythn/retrosynth/AI_HANDOFF.md:` | The log rows lacked the assumed additional text; appended this record using only the stable template-row context. |
| 2026-12-29 | Copilot (Copilot SDK in VS Code) | Browser tab click and file-payload setup using the automation harness | `locator.click: Timeout 10000ms exceeded` while waiting for the element to be visible, enabled and stable; `ReferenceError: Buffer is not defined`; `ReferenceError: TextEncoder is not defined` | Harness limitations, not application errors. A DOM click and a browser `File`/`DataTransfer` change event exercised the UI callback and completed the import successfully; native file-picker behavior was not tested. |
| 2026-12-29 | Copilot (Copilot SDK in VS Code) | Probe `/api/status` without a bearer token and stop both temporary servers with one multi-PID kill command | `{"detail":"Missing or invalid local API token"}` (HTTP 401); `Command not executed. The 'kill' command must specify at least one numeric PID. Usage: kill <PID> or kill -9 <PID>.` | Expected API authentication rejection; browser-authenticated requests succeeded. The command runner accepts one PID per `kill` call, so both exact temporary PIDs were stopped separately and the isolated QA database was removed. |
| 2026-12-29 | Copilot (Copilot SDK in VS Code) | Two documentation patch attempts to record post-fix engine results | `Failed to find expected lines in /home/johnapple/retroisythn/retrosynth/AI_HANDOFF.md: observed. With the corrected app config, direct CLI solved ibuprofen in 3 steps; an isolated browser search also completed with 3 steps, 746 routes, and a displayed 3-reaction tree.`<br>`Failed to find expected lines in /home/johnapple/retroisythn/retrosynth/docs/STATUS.md: report API requests (HTTP 200) plus browser blob links were verified. Earlier unsolved ethanol output predates the policy-order fix; ethanol has not been rerun with the corrected adapter. Do not equate an engine-solved output with independently validated chemistry.` | Patch context used stale wording and an inexact final phrase; inspected current lines and applied narrower updates. No source files were lost or changed by the failed attempts. |
| 2026-12-29 | Copilot (Copilot SDK in VS Code) | First SAMPLE-only screening smoke script attempted to read `ImportReport.snapshot` | `AttributeError: 'ImportReport' object has no attribute 'snapshot'. Did you mean: 'snapshot_id'?` | Test harness assumed an object property not exposed by the API. Re-ran successfully by loading `ReferenceSnapshot` using `snapshot_id`; no application data was changed. |
Template row: `| YYYY-MM-DD | who | command or action | exact error text | cause; fixed / open / workaround |`
