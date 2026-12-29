# Third-party license inventory

Inventory checked 2026-12-29 from the installed Python 3.12 AiZynthFinder environment's
distribution metadata/license files and the exact `frontend/package-lock.json` metadata.
This is an inventory, not a replacement for the license texts shipped by each dependency.

## Direct Python dependencies

| Distribution | Installed version | License reported by distribution metadata |
|---|---:|---|
| RDKit | 2023.9.6 | BSD-3-Clause (`License`) |
| FastAPI | 0.170.1 | MIT (`License-Expression`) |
| Uvicorn | 0.58.0 | BSD-3-Clause (`License-Expression`) |
| Pydantic | 2.14.4 | MIT (`License-Expression`) |
| SQLAlchemy | 2.1.10 | MIT (`License-Expression`) |
| Alembic | 1.20.1 | MIT (`License-Expression`) |
| HTTPX | 0.29.0 | BSD-3-Clause (`License-Expression`) |
| Jinja2 | 3.1.6 | BSD-3-Clause (installed `LICENSE.txt`; distribution metadata license field absent) |
| PyYAML | 6.0.5 | MIT (`License`) |
| python-multipart | 0.0.37 | Apache-2.0 (`License-Expression`) |
| keyring | 25.7.0 | MIT (`License-Expression`) |
| AiZynthFinder | 4.4.1 | MIT (`License`) |
| PyArrow | 19.0.1 | Apache Software License (`License`); installed distribution provides `LICENSE.txt` |

Python versions are the resolved lock/runtime versions, not minimums in `requirements.txt`.
The repository's separate `.venv` currently has PyArrow 27.0.0 instead of the locked 19.0.1;
it is not the AiZynthFinder runtime used for real engine integration. Do not treat that venv
as a clean installation of the runtime lock.

## Direct frontend dependencies

| Package | Lockfile version | License in lockfile |
|---|---:|---|
| react | 18.3.1 | MIT |
| react-dom | 18.3.1 | MIT |
| @types/react | 18.3.33 | MIT |
| @types/react-dom | 18.3.7 | MIT |
| @vitejs/plugin-react | 5.2.0 | MIT |
| TypeScript | 5.9.3 | Apache-2.0 |
| Vite | 7.3.8 | MIT |

All 121 frontend lockfile package entries expose license metadata: 112 MIT, 2 Apache-2.0,
1 CC-BY-4.0, 5 ISC, and 1 BSD-3-Clause. The full package/version/license records remain in
`frontend/package-lock.json`.

## Separately distributed data and tools

- AiZynthFinder's Python distribution reports MIT. This does **not** establish the license for
  its separately downloaded expansion models, filters, or stock data. Those local assets'
  applicable terms remain **UNVERIFIED** and the assets must not be redistributed.
- OPSIN 2.10.0 installer artifact is not included in this repository; its upstream project
  license was recorded as MIT. Recheck the upstream notice when updating that artifact.
- No model weights or regulatory reference dataset are included in this repository.

This inventory covers the direct application dependencies and summarizes all frontend lockfile
entries. It is not a complete standalone notice bundle for every transitive Python dependency;
consult installed distribution metadata and license files when producing a redistributable bundle.
