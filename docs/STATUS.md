# Status

| Area | Implemented | Tested here | Notes |
|---|---|---|---|
| RDKit validation, InChIKey, SVG, SDF/MOL/CSV import | yes | yes (unit) | normalization shown, never applied |
| Screening statuses + labels | yes | yes (unit + API) | no-match always "not clearance" |
| Reference import / snapshots / rollback | yes | yes | all-or-nothing on provenance errors |
| Evidence lookup (Brave) | yes | yes (mocked HTTP) | no real API call ever made in tests |
| Local-only: no external request | yes | yes | |
| HTML / CSV reports | yes | yes (reproducible) | PDF **not implemented** |
| AiZynthFinder adapter | yes | diagnostics with engine installed | Models/config not downloaded; real search/cancel test **skipped** |
| Install / doctor / launch scripts | yes | installer + doctor on Pop!_OS 24.04 | `pip check` clean; install script reports API-only because Node/npm unavailable |
| Web UI | first version | Node 20 build + local server smoke test; earlier headless UI smoke test | Production dependency audit clean; 2 advisories remain in build/dev tooling; route tree rendering unverified against real engine output |
| Alembic migrations | no | - | simple version table |
| ASKCOS / LARC | no | - | not evaluated |
| OS keyring storage UI | partial | no | read path implemented |
| ZIP release | no | - | |
| Dependency lock | yes | yes (fresh Python 3.12 install) | Lock uses available `rpds-py` 2026.9.1; clean install verified |
