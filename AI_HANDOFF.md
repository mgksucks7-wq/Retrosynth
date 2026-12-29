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
screening against user-supplied source-attributed data, optional live evidence lookup, HTML/CSV reports.
Original spec: the owner's "Master Build Prompt: Fully Functional Local Molecular AI Workstation"
(not stored in the repo; its requirements are summarized below).

Owner: GitHub `mgksucks7-wq`. Repo is **private** and must stay private.

## 2. Non-negotiable rules (from the spec)
1. **Screen and flag; never optimize routes to evade chemical controls.** Do not add precursor
   substitution, route ranking, or search objectives aimed at avoiding DEA or other controls.
2. "No exact match" must never read as safe / legal / unregulated / approved. It is always "not clearance".
3. Listed, possible, conflicting, unknown or unreviewed items block any "compliant" label.
   `screening.compliance_label` is the single place this is decided; tests enforce it.
4. Never ship invented regulatory entries. Only the fake rows in `data/templates/sample_nonregulatory_test_data.csv`
   (every row labeled SAMPLE TEST DATA, imported with the sample flag).
5. Never fabricate routes or mock success in production code. No engine/models = HTTP 503.
6. Privacy: local-only mode ON and external search OFF by default. No telemetry. Any external query
   must be previewed and confirmed. Never send project files or molecule lists to a search API.
7. Bind to 127.0.0.1 only. Subprocesses use argument arrays, never shell strings.
8. Be honest in status docs: implemented vs tested vs untested vs unavailable.

## 3. Layout
```
backend/app/
  config.py          Settings; data lives in ~/MolecularAI (override RETROSYNTH_HOME)
  chem.py            RDKit validation; normalization is REPORTED, not applied
  db.py              SQLAlchemy models (SQLite); schema_meta version row; audit_log
  screening.py       Match logic, statuses, compliance_label
  reference_data.py  CSV/JSON import, provenance validation, snapshots, rollback (deactivate)
  evidence.py        Brave Search adapter: guards, confirm, rate limit, cache, domain allowlist
  retro.py           AiZynthFinder adapter: diagnostics, JobRunner (subprocess, cancel, timeout)
  reports.py         HTML (Jinja2, autoescape) and CSV
  main.py            FastAPI app, Host/Origin checks, all /api routes
frontend/            React + TS + Vite single-page UI (builds to frontend/dist, served by FastAPI)
tests/               pytest (50 pass, 1 integration skipped without engine)
scripts/             install, download_models, doctor, launch, uninstall, freeze
docs/                ADR-001, STATUS, INSTALL, TROUBLESHOOTING, LICENSES, EVIDENCE
reports/             TEST_REPORT.md
```
Run tests: `pip install -r requirements-dev.txt && pytest`. Dev server: `python -m uvicorn backend.app.main:create_app --factory --port 8765`.

## 4. State as of 2026-12-28
Done and tested here (sandbox, Python 3.13, no GPU, no engine): everything in section 3 except the items
below. See `docs/STATUS.md` and `reports/TEST_REPORT.md`.

**Not done:**
- PDF export (API returns 400 for format=pdf). Alembic migrations (only `create_all` + version row).
- ASKCOS / LARC integration (not evaluated). Graph library for routes (UI uses a nested list).
- API-key entry in the UI (key is read from OS keyring or `RETROSYNTH_SEARCH_API_KEY`; nothing writes the keyring).
- Delete-project / export-project actions, projects UI (the `projects` table exists but is unused), per-reagent
  screening of route intermediates (see Open questions).
- A per-launch API auth token (only Host/Origin checks exist).
- `requirements.lock` (generate with `scripts/freeze.sh` after a verified install).

**Written but never run:**
- `scripts/install.sh`, `download_models.sh`, `launch.sh`, `uninstall.sh` on real Pop!_OS. Only `bash -n`
  and `doctor.sh` on a bare box.
- The AiZynthFinder adapter against a real install. The integration test `test_real_search_and_cancel`
  is skipped here. Treat `retro.parse_output` and the UI's `Tree` component as unverified.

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
| WebFetch of AiZynthFinder docs: first attempt rate-limited; the config page did **not** describe `download_public_data` or the `config.yml` it writes | The config layout written by `download_public_data` is UNVERIFIED. `retro._referenced_paths` only checks keys `model`, `template`, `templates`, `path` under `expansion`/`filter`/`stock`; real configs may use other shapes (for example `policy_model`, or a stock given as a bare string). Verify against a real downloaded config. |
| System Python here is 3.13 | AiZynthFinder 4.4.1 supports only Python 3.10-3.12, so it could not be installed or tested in this sandbox. The app env is pinned to 3.12 (`environment.yml`), matching `requirements.lock`. |

## 6. Verified upstream facts (retrieved 2026-12, re-check before relying)
- AiZynthFinder 4.4.1 (Dec 9, 2025), MIT license, Python >=3.10,<3.13, `pip install aizynthfinder[all]`.
- `download_public_data <folder>` fetches stock + expansion policy (+ optional filter) and writes `config.yml`.
- `aizynthcli --config C --smiles S --output O --nproc N`; `--smiles` may be a string or a file. Default output
  `output.json.gz`, readable with `pd.read_json(..., orient="table")`; columns include `target`, `is_solved`,
  `number_of_routes`, `top_score`, `search_time`, `trees`.
- Search limits come from the config `search:` section: `iteration_limit` (100), `time_limit` (120 s),
  `return_first`, `max_transforms` (6). The adapter copies the config per job and overrides only these.
- The public model/stock data have their own license terms. Check before redistributing.
- Brave Search API: documented endpoint used in `evidence.py`; plans, limits and cost are the provider's.
  Not exercised against the real service.

## 7. Open questions for the owner
1. Should reagents/solvents from route output be screened too? The engine output may not list them. Reports
   currently state that unlisted reagents were not screened.
2. Which official sources will the owner import as reference data (and in what format)? None ship by default.
3. Is the owner fine with the Brave provider, or do they prefer another documented API?
4. Should PDF export use WeasyPrint (system libraries) or browser print-to-PDF?

## 8. Suggested next steps (in order)
1. On the target machine run the install scripts; fix whatever `doctor.sh` reports; record real errors in section 5.
2. Run a real search; compare the output with `parse_output` and `Tree`; fix both; un-skip/extend the integration test.
3. Verify the real `config.yml` shape and update `_referenced_paths` and `build_job_config`.
4. Add the keyring write path, projects UI, export/delete, and Alembic.
5. Generate `requirements.lock`; add CI running pytest.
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

## 11. Error log (append newest at the bottom; never delete, mark `fixed`)
| Date | Author | What you tried | Exact error / symptom | Cause / status |
|---|---|---|---|---|
| 2026-12-28 | Claude Sonnet 5.5 | See section 5 for the errors from the initial build | - | Copy new entries here going forward |
| 2026-12-28 | Copilot (GPT-5.2) | `pip install -r requirements-dev.txt` in a new Python 3.12 virtualenv | `ResolutionImpossible: aizynthfinder 4.4.1 requires rdkit>=2023.9.1,<2024.0.0; requirements.txt requested rdkit>=2024.3` | fixed; dependency range aligned in requirements.txt |
| 2026-12-28 | Copilot (GPT-5.2) | `git push` to `origin/main` | `remote: Permission to mgksucks7-wq/retrosynth.git denied to johnnyboysksks; HTTP 403` | open; active GitHub account lacks write permission to this repository |

Template row: `| YYYY-MM-DD | who | command or action | exact error text | cause; fixed / open / workaround |`
