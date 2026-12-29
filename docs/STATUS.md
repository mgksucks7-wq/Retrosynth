# Status

| Area | Implemented | Tested here | Notes |
|---|---|---|---|
| RDKit validation, InChIKey, SVG, SDF/MOL/CSV import | yes | yes (unit) | normalization shown, never applied |
| Saved-molecule projects and route history | yes | API lifecycle, job-link, deletion-preservation and v1-to-v2 migration tests; browser create/save and real search-history reopen smoke test | Projects organize molecules and searches, can export JSON, and can be deleted without deleting saved jobs or compounds; JSON import and browser download capture are not automated |
| Offline chemical-name to SMILES conversion | yes; OPSIN 2.10.0 plus local `aspirin` alias; no external query; target names auto-convert on search | API, resolver unit tests, real ethanol/aspirin conversion, direct-name search UI smoke test | Systematic/IUPAC names supported by OPSIN; not every common name. Verified MIT jar installed under `~/MolecularAI/tools/opsin` |
| Screening statuses + labels | yes | yes (unit + API) | no-match always "not clearance"; supported categories include reproductive/developmental toxicity, irritation, sensitization, corrosivity, and environmental toxicity |
| Reference import / snapshots / rollback | yes | yes | all-or-nothing on provenance errors |
| Evidence lookup (Brave) | yes | yes (mocked HTTP) | no real API call ever made in tests |
| Local-only: no external request | yes | yes | |
| HTML / CSV / JSON reports | yes, including engine-job route data and screening | yes (API tests; JSON download action generated a blob link in the browser) | Match records and report outputs carry snapshot labels and SHA-256. Browser print-to-PDF action is present; actual PDF file capture is not automated. External research evidence is not linked to reports; omitted reagents/solvents are disclosed |
| AiZynthFinder adapter | yes; configured stock and per-job user-provided starter stocks supported | real searches, custom-stock selection, and cancellation integration passed | User starter list replaces the configured catalog for that search. Models/config installed locally; ethanol is not in stock and the engine generated no disconnection (one target node, zero transforms); aspirin also returned an unsolved target-only tree. No useful synthesis route has been demonstrated |
| Install / doctor / launch scripts | yes | installer, doctor, model download and `launch.sh` run on Pop!_OS 24.04; custom `OPSIN_JAR` override and uninstall cancellation tested | Full environment removal via `uninstall.sh` not performed |
| Clickable desktop launcher | yes | generated per-user app-menu/Desktop entries validate; launcher detection and shortcut lifecycle tests pass | Opens an existing local Retrosynth or starts the server and opens the browser; graphical click-through was not separately launched |
| Web UI | target-first workflow; local name-to-SMILES conversion; optional available-chemical SMILES entry/import; result compounds filter by status and text; project-linked search history; report downloads | Node 20 build and manual browser checks across all seven tabs, name conversion, real search, cancellation, screening/provenance display, project create/save/reopen, and SMI file import | Name conversion is local; unsupported common names fail explicitly. Blank inventory uses configured catalog; supplied list becomes only stock. Incomplete trees are labeled as such; if target stock is found, the UI says so without claiming a route. Ethanol searches completed but were unsolved; no useful synthesis route has been demonstrated. Browser download event capture is limited; JSON report API and blob link were verified. Full frontend audit reports 0 vulnerabilities |
| ASKCOS / LARC | no | - | not evaluated; licensing/model requirements need research |
| OS keyring storage UI | yes | keyring write/error API tests; frontend build | key is sent only to local API, stored by OS keyring, never returned or audited |
| Schema migration framework | partial | v1-to-v2 migration test preserves existing jobs | SQLite schema has a manual versioned migration; Alembic is not yet used |
| Per-launch API token | yes | token-required/rejection/rotation tests | random in-memory token per app start; no-store session endpoint; frontend keeps it only in memory |
| CI | yes | workflow added; not run on GitHub | Python 3.12 tests and Node 20 build |
| ZIP release | no | - | |
| Dependency lock | yes | installed in an isolated Python 3.12 virtualenv; `pip check` clean | pins NumPy 1.26.4, PyArrow 19.0.1, and available `rpds-py` 2026.9.1 |

Latest backend verification: `./.venv/bin/pytest -q` -> 95 passed, 1 skipped. With `AIZYNTH_CONFIG` and the engine
environment on `PATH`, the real integration test -> 1 passed (search, custom user-stock selection, and process-group
cancellation). In the isolated browser, benign searches were run both with optional user stock and with the field
blank; a separate aspirin search was canceled through the UI and reached `cancelled`. The ethanol searches completed
but returned no complete route; ethanol was not in the configured catalog in the blank-stock search. Route-compound
status and text filters worked. Screening and route JSON report endpoints returned 200 and created blob links. A real
aspirin run previously returned `is_solved=false`, 0 steps, 1 root node; this is engine output, not a generated route.
Model/stock-specific licensing could not be verified; downloaded assets remain local and must not be redistributed.
