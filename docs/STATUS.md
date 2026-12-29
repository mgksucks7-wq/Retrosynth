# Status

| Area | Implemented | Tested here | Notes |
|---|---|---|---|
| RDKit validation, InChIKey, SVG, SDF/MOL/CSV import | yes | yes (unit) | normalization shown, never applied |
| Screening statuses + labels | yes | yes (unit + API) | no-match always "not clearance" |
| Reference import / snapshots / rollback | yes | yes | all-or-nothing on provenance errors |
| Evidence lookup (Brave) | yes | yes (mocked HTTP) | no real API call ever made in tests |
| Local-only: no external request | yes | yes | |
| HTML / CSV reports | yes, including engine-job route data and screening | yes (API tests) | Browser print-to-PDF action implemented; actual browser PDF generation not automated. Reports disclose omitted reagents/solvents |
| AiZynthFinder adapter | yes; real config paths and stock selection handled | real search and cancellation integration passed | Models/config installed locally; aspirin search completed but returned an unsolved target-only tree (0 steps). No useful aspirin disconnection has been demonstrated |
| Install / doctor / launch scripts | yes | installer, doctor, and model download reported run on Pop!_OS 24.04; doctor run in this session | `launch.sh` and `uninstall.sh` not reverified end-to-end |
| Web UI | first version, including route compound screen/status filter, keyring entry, and print/export controls | Node 20 build and manual browser smoke test with real engine output | Aspirin tree was target-only and unsolved; UI showed UNKNOWN without reference data, then clearly marked `LISTED (SAMPLE TEST DATA)` and filtered it. Full frontend audit reports 0 vulnerabilities |
| Alembic migrations | no | - | simple version table |
| ASKCOS / LARC | no | - | not evaluated; licensing/model requirements need research |
| OS keyring storage UI | yes | keyring write/error API tests; frontend build | key is sent only to local API, stored by OS keyring, never returned or audited |
| Projects history/export/delete | no | - | `projects` table exists but is unused |
| Per-launch API token | yes | token-required/rejection/rotation tests | random in-memory token per app start; no-store session endpoint; frontend keeps it only in memory |
| CI | yes | workflow added; not run on GitHub | Python 3.12 tests and Node 20 build |
| ZIP release | no | - | |
| Dependency lock | yes | installed in an isolated Python 3.12 virtualenv; `pip check` clean | pins NumPy 1.26.4, PyArrow 19.0.1, and available `rpds-py` 2026.9.1 |

Latest backend verification: `pytest -q` -> 63 passed, 1 skipped. With `AIZYNTH_CONFIG` and the engine environment
on `PATH`, the real integration test -> 1 passed (search plus process-group cancellation). A real aspirin run returned
`is_solved=false`, 0 steps, 1 root node; this is engine output, not a generated route. Model/stock-specific licensing
could not be verified; downloaded assets remain local and must not be redistributed.
