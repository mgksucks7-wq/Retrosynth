# Status

| Area | Implemented | Tested here | Notes |
|---|---|---|---|
| RDKit validation, InChIKey, SVG, SDF/MOL/CSV import | yes | yes (unit) | normalization shown, never applied |
| Saved-molecule projects and route history | yes | API lifecycle, job-link, deletion-preservation, JSON molecule import, and v1-to-v2 migration tests; browser create/save, real search-history reopen, and isolated JSON import smoke tests | Project JSON import restores validated molecule records atomically; browser import displayed the new ethanol project and explicitly reported that search history was not recreated. Native file-picker behavior and export/download round-trip remain untested |
| Offline chemical-name to SMILES conversion | yes; OPSIN 2.10.0 plus local `aspirin` alias; no external query; target names auto-convert on search | API, resolver unit tests, real ethanol/aspirin conversion, direct-name search UI smoke test | Systematic/IUPAC names supported by OPSIN; not every common name. Verified MIT jar installed under `~/MolecularAI/tools/opsin` |
| Screening statuses + labels | yes | yes (unit + API) | no-match always "not clearance"; supported categories include reproductive/developmental toxicity, irritation, sensitization, corrosivity, and environmental toxicity |
| Reference import / snapshots / rollback | yes | yes | all-or-nothing on provenance errors |
| Evidence lookup (Brave) | yes | yes (mocked HTTP) | no real API call ever made in tests |
| Local-only: no external request | yes | yes | |
| HTML / CSV / JSON reports | yes, including engine-job route data and screening | yes (API tests; JSON download action generated a blob link in the browser) | Match records and report outputs carry snapshot labels and SHA-256. Browser print-to-PDF action is present; actual PDF file capture is not automated. External research evidence is not linked to reports; omitted reagents/solvents are disclosed |
| AiZynthFinder adapter | yes; configured stock and per-job user-provided starter stocks supported; route search is independent of screening results | real direct CLI and app-adapter searches, custom-stock selection, cancellation integration, and a real solved route passed | Fixed policy-order loss in copied YAML: default key sorting moved `ringbreaker` ahead of `uspto`, which the CLI selected first. Current adapter preserves order. Direct CLI aspirin, ethanol, and paracetamol each reported a 1-step solve; isolated `JobRunner` searches solved aspirin in 1 step and ibuprofen in 3. Browser UI ibuprofen solved in 3 steps. Ethanol/paracetamol post-fix checks were direct CLI only, not app UI searches. Engine-generated routes still require expert chemistry validation |
| Install / doctor / launch scripts | yes | installer, doctor, model download and `launch.sh` run on Pop!_OS 24.04; custom `OPSIN_JAR` override and uninstall cancellation tested | Full environment removal via `uninstall.sh` not performed |
| Clickable desktop launcher | yes | generated per-user app-menu/Desktop entries validate; launcher detection and shortcut lifecycle tests pass | Opens an existing local Retrosynth or starts the server and opens the browser; graphical click-through was not separately launched |
| Web UI | target-first workflow; local name-to-SMILES conversion; optional available-chemical SMILES entry/import; route tree; route-compound status/text filters; project-linked search history; report exports | Node 20 build and manual browser checks across all seven tabs; real ibuprofen route search/render, all-unknown route screening, filter, project create/save/reopen, and HTML/CSV/JSON exports | Corrected live route rendered three reaction nodes; 14 compounds from 8 displayed routes showed UNKNOWN / Not clearance with no reference records. HTML/CSV/JSON report APIs returned 200 and created browser blob links. File download capture, actual PDF file, and chemical validity of model output are unverified |
| ASKCOS / LARC | no | - | not evaluated; licensing/model requirements need research |
| OS keyring storage UI | yes | keyring write/error API tests; frontend build | key is sent only to local API, stored by OS keyring, never returned or audited |
| Schema migration framework | yes | Alembic v1-to-current upgrade test verifies preserved jobs and an owner-only pre-migration SQLite backup; fresh DB stamping tested | Production DB migrated to schema v2 with all 5 jobs preserved; pre-migration backup is `/home/johnapple/MolecularAI/retrosynth.pre-migration-20261229T224556.756052Z.sqlite3` |
| Manual database backup / copy-restore | yes | Temporary-database tests verify backup and restore-to-new-file, SQLite integrity, preserved rows, owner-only permissions, same-file refusal, and no-overwrite behavior | Run `./.venv/bin/python scripts/backup_database.py`; in-place restore and recovery testing remain unavailable |
| Per-launch API token | yes | token-required/rejection/rotation tests | random in-memory token per app start; no-store session endpoint; frontend keeps it only in memory |
| CI | yes | workflow added; not run on GitHub | Python 3.12 tests and Node 20 build |
| ZIP release | yes | Source-only `retrosynth-0.2.0.zip` generated from committed HEAD | Excludes model assets, databases, secrets, and generated frontend build |
| Dependency lock | yes | installed in an isolated Python 3.12 virtualenv; `pip check` clean | pins NumPy 1.26.4, PyArrow 19.0.1, and available `rpds-py` 2026.9.1 |

Latest backend verification: `./.venv/bin/pytest -q` -> latest results are recorded in `reports/TEST_REPORT.md`. The repository `.venv`'s PyArrow
27.0.0 import fails against NumPy 1.26.4; tests do not require that import. The AiZynthFinder environment uses the
locked PyArrow 19.0.1. With `AIZYNTH_CONFIG` and the engine
environment on `PATH`, the real integration test -> 1 passed (search, custom user-stock selection, and process-group
cancellation). Direct CLI searches with the installed config reported 1-step solves for aspirin, ethanol, and
paracetamol; the ethanol and paracetamol post-fix checks used 100 iterations and selected the `uspto` policy.
An isolated app-adapter `JobRunner` run also solved aspirin in 1 step and ibuprofen in 3 steps with parsed trees.
In an isolated browser, a project-bound ibuprofen search completed with the real AiZynthFinder 4.4.1
engine, showing 746 routes and a 3-reaction route tree. Route screening enumerated 14 unique compounds across
8 displayed routes and returned UNKNOWN / Not clearance for each with an empty reference database; the UI
disclosed that unlisted reagents/solvents are omitted. Status/text filters, project history reopen, and HTML/CSV/JSON
report API requests (HTTP 200) plus browser blob links were verified. Earlier unsolved ethanol output predates the
policy-order fix; post-fix direct CLI searches solved ethanol and paracetamol in one step each. Their app UI search
flows have not been separately exercised. Do not equate an engine-solved output with independent chemistry
validation.
Model/stock-specific licensing could not be verified; downloaded assets remain local and must not be redistributed.
