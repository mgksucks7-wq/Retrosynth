# Baseline results (before audit repairs)

**Captured:** 2026-12-29, before changes in this audit to screening/import/report behavior.

## Automated baseline

| Check | Result |
|---|---|
| Backend default suite | `./.venv/bin/pytest -q` — **76 passed, 1 skipped**. The real-engine case is skipped when the isolated pytest fixture has no model/config path. |
| Real AiZynthFinder integration | With local engine environment and config — **1 passed, 8 deselected**. Configured stock, custom starter stock and process-group cancellation exercised. |
| Frontend | TypeScript check and Vite production build passed. |
| Doctor | `scripts/doctor.sh` reported runtime dependencies, frontend, model/config files and OPSIN present; it correctly warned that file presence alone does not prove model loading. |
| Dependency integrity | `pip check` passed in repository venv and micromamba `retrosynth` environment. |
| Baseline failures | No failed test. The skipped integration case was expected and separately run with the actual local engine. |

## Host/runtime baseline

- Pop!_OS 24.04 LTS; Linux kernel `7.3.9-76070309-generic`.
- 32 logical CPUs; 62 GiB RAM; 15 GiB swap; root filesystem 458 GiB, 49 GiB free (89% used).
- NVIDIA GeForce RTX 4090 Laptop GPU, 16,376 MiB VRAM, driver 620.85.02.
- Repository `.venv`: Python 3.12.3. Separate micromamba `retrosynth` engine environment uses Python 3.12.16.
- AiZynthFinder 4.4.1, RDKit 2023.09.6 and ONNX Runtime 1.26.0 were present. ONNX providers were Azure and CPU; no CUDA provider was reported. GPU inference is not claimed.
- Local model/config and OPSIN files were present; no large files were downloaded as part of this audit.

## Baseline isolated application workflow

The app ran on a separate loopback port and data folder. Manual checks validated benign/invalid structures; created a
project; saved ethanol; ran a real engine search; reopened the search from history; imported the repository's synthetic
sample records; screened; and received HTML/CSV report API responses. The observed ethanol search returned an
incomplete target-only tree (zero transforms); it did not produce a route. A separate aspirin run was likewise
unsolved. The evidence preview was reviewed and canceled; no external request was sent. The UI did not yet expose
JSON reports, and dataset snapshot identity was not attached to individual screening matches/reports.

The sample data is fabricated and is not regulatory evidence. No live search, clean-room installation, destructive
uninstall, PDF file capture, or network-disabled end-to-end test was performed.
