# Status

| Area | Implemented | Tested here | Notes |
|---|---|---|---|
| RDKit validation, InChIKey, SVG, SDF/MOL/CSV import | yes | yes (unit) | normalization shown, never applied |
| Screening statuses + labels | yes | yes (unit + API) | no-match always "not clearance" |
| Reference import / snapshots / rollback | yes | yes | all-or-nothing on provenance errors |
| Evidence lookup (Brave) | yes | yes (mocked HTTP) | no real API call ever made in tests |
| Local-only: no external request | yes | yes | |
| HTML / CSV reports | yes | yes (reproducible) | PDF **not implemented** |
| AiZynthFinder adapter | yes | diagnostics only | real search/cancel test **skipped** (engine absent) |
| Install / doctor / launch scripts | yes | syntax + doctor on bare box | **not run on Pop!_OS** |
| Web UI | first version | built + manual headless smoke test | route tree rendering unverified against real engine output |
| Alembic migrations | no | - | simple version table |
| ASKCOS / LARC | no | - | not evaluated |
| OS keyring storage UI | partial | no | read path implemented |
| ZIP release | no | - | |
| Dependency lock | yes | yes (Python 3.12 install) | `requirements.lock` generated and the RDKit/AiZynthFinder ranges were resolved |
