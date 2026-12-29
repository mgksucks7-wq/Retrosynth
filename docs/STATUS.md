# Status

| Area | Implemented | Tested here | Notes |
|---|---|---|---|
| RDKit validation, InChIKey, SVG, SDF/MOL/CSV import | yes | yes (unit) | normalization shown, never applied |
| Saved-molecule projects and route history | yes | API lifecycle, job-link, deletion-preservation and v1-to-v2 migration tests; browser create/save and real search-history reopen smoke test | Projects organize molecules and searches, can export JSON, and can be deleted without deleting saved jobs or compounds; JSON import and browser download capture are not automated |
| Offline chemical-name to SMILES conversion | yes; OPSIN 2.10.0 plus local `aspirin` alias; no external query; target names auto-convert on search | API, resolver unit tests, real ethanol/aspirin conversion, direct-name search UI smoke test | Systematic/IUPAC names supported by OPSIN; not every common name. Verified MIT jar installed under `~/MolecularAI/tools/opsin` |
| Screening statuses + labels | yes | yes (unit + API) | no-match always "not clearance" |
| Reference import / snapshots / rollback | yes | yes | all-or-nothing on provenance errors |
| Evidence lookup (Brave) | yes | yes (mocked HTTP) | no real API call ever made in tests |
| Local-only: no external request | yes | yes | |
| HTML / CSV reports | yes, including engine-job route data and screening | yes (API tests) | Browser print-to-PDF action implemented; actual browser PDF generation not automated. Reports disclose omitted reagents/solvents |
| AiZynthFinder adapter | yes; configured stock and per-job user-provided starter stocks supported | real searches, custom-stock selection, and cancellation integration passed | User starter list replaces the configured catalog for that search. Models/config installed locally; ethanol is not in stock and the engine generated no disconnection (one target node, zero transforms); aspirin also returned an unsolved target-only tree. No useful synthesis route has been demonstrated |
| Install / doctor / launch scripts | yes | installer, doctor, model download and `launch.sh` run on Pop!_OS 24.04; custom `OPSIN_JAR` override and uninstall cancellation tested | Full environment removal via `uninstall.sh` not performed |
| Web UI | target-first workflow; local name-to-SMILES conversion; optional available-chemical SMILES entry/import; result compounds filter by status and text; project-linked search history | Node 20 build and manual browser conversion, real search, screening/filter, project create/save/reopen, and SMI file import flows | Name conversion is local; unsupported common names fail explicitly. Blank inventory uses configured catalog; supplied list becomes only stock. Incomplete trees are labeled as such; if target stock is found, the UI says so without claiming a route. Ethanol searches completed but were unsolved; no useful synthesis route has been demonstrated. Full frontend audit reports 0 vulnerabilities |
| ASKCOS / LARC | no | - | not evaluated; licensing/model requirements need research |
| OS keyring storage UI | yes | keyring write/error API tests; frontend build | key is sent only to local API, stored by OS keyring, never returned or audited |
| Schema migration framework | partial | v1-to-v2 migration test preserves existing jobs | SQLite schema has a manual versioned migration; Alembic is not yet used |
| Per-launch API token | yes | token-required/rejection/rotation tests | random in-memory token per app start; no-store session endpoint; frontend keeps it only in memory |
| CI | yes | workflow added; not run on GitHub | Python 3.12 tests and Node 20 build |
| ZIP release | no | - | |
| Dependency lock | yes | installed in an isolated Python 3.12 virtualenv; `pip check` clean | pins NumPy 1.26.4, PyArrow 19.0.1, and available `rpds-py` 2026.9.1 |

Latest backend verification: `./.venv/bin/pytest -q` -> 76 passed, 1 skipped. With `AIZYNTH_CONFIG` and the engine
environment on `PATH`, the real integration test -> 1 passed (search, custom user-stock selection, and process-group
cancellation). The UI was exercised against the real local engine using an isolated data folder, both with optional
user stock and with the field blank. The ethanol searches completed but returned no complete route; ethanol was not
in the configured catalog in the blank-stock search. Route-compound status and text filters worked. A real aspirin
run previously returned `is_solved=false`, 0 steps, 1 root node; this is engine output, not a generated route.
Model/stock-specific licensing could not be verified; downloaded assets remain local and must not be redistributed.
