# Final acceptance report

**Audit date:** 2026-12-29
**Overall result:** **NOT RELEASE READY**

## Requirement counts

Counts are by the 71 traceability IDs in `REQUIREMENTS_TRACEABILITY.md`; grouped subchecks are not counted as
separate IDs.

| Status | Count |
|---|---:|
| PASS | 40 |
| FAIL | 0 |
| PARTIAL | 20 |
| MISSING | 5 |
| BLOCKED | 3 |
| UNVERIFIED | 3 |
| **Total** | **71** |

No FAIL means no final automated check failed; it does not mean every feature passed. Missing/unverified and partial
requirements remain release gaps.

## Feature results

| Feature | Implementation and test | Result |
|---|---|---|
| Chemistry input | RDKit validation and identifiers tested for benign, malformed, charged, stereochemical and mixture examples; local OPSIN name conversion exercised in API/UI | PASS for tested flows; edge import/identity cases remain partial |
| Actual retrosynthesis | AiZynthFinder 4.4.1 direct CLI and app-adapter jobs used local models/config; aspirin, ethanol and paracetamol reported one-step solves; ibuprofen solved in 3 steps through both the adapter and browser; stock selection and cancellation exercised | Route search and display work for observed targets. Ethanol/paracetamol post-fix runs were CLI-only, not app UI workflows. Model-generated chemistry has not been independently validated |
| Hazard/regulatory screening | Synthetic isolated records exercise exact structure/CAS/source, name-only possible match, conflicts, UNKNOWN and NO MATCH | Logic works; no authoritative dataset is present, so no real regulatory conclusion can be drawn |
| Evidence lookup | Mocked Brave-compatible transport tests cover confirmation, local-only, errors, cache and source allowlist | No live provider request; research evidence is not linked to reports |
| Projects/database | Project create/save, history reopen, molecule-only JSON import in API and isolated browser, migration and preservation on deletion; project audit and manual integrity-checked backup/restore-to-new-file tested | Core persistence and copy restore work; job history is not recreated from project JSON; live database restore and corruption recovery remain unverified |
| GUI | All seven existing tabs navigated; real 3-step route rendered; project save/history reopen/import, route screening/filter, HTML/CSV/JSON exports and cancellation exercised | Existing flows work for tested cases; native file picker, saved-download file/PDF output, several dedicated work areas, and responsive/accessibility remain unverified |
| Reports | HTML escaping, CSV parsing/columns and JSON report shapes/provenance tested; screening and route JSON blob links observed in browser | HTML/CSV/JSON generation works; saved download file and actual PDF are unverified; research evidence is omitted explicitly |
| Installer/launcher | Prior target-host install/launch/doctor and dependency checks recorded | Existing setup works; clean/interrupted installation and full uninstall were not run |

## System results

- **OS:** Pop!_OS 24.04 LTS; Linux `7.3.9-76070309-generic`.
- **CPU/RAM/disk:** 32 logical CPUs; 62 GiB RAM; 15 GiB swap; 458 GiB root volume, 49 GiB free (89% used).
- **GPU:** NVIDIA GeForce RTX 4090 Laptop GPU, 16,376 MiB VRAM, driver 620.85.02.
- **Python:** repository test venv 3.12.3; separate AiZynthFinder micromamba environment 3.12.16.
- **Chemistry/engine:** RDKit 2023.09.6; AiZynthFinder 4.4.1 with local models/config; real search integration passed.
- **ONNX/GPU:** ONNX Runtime 1.26.0 providers reported Azure and CPU, no CUDA provider. GPU inference is not claimed.
- **Dependencies:** `pip check` reports no declared conflicts, but importing repository `.venv` PyArrow 27.0.0
  fails against NumPy 1.26.4. The AiZynthFinder environment uses locked PyArrow 19.0.1; Vite production build and
  TypeScript check passed.
- **Database:** SQLite schema version 2; Alembic v1-to-current migration and pre-migration backup tests pass. Production DB migration preserved all 5 jobs; backup retained at `/home/johnapple/MolecularAI/retrosynth.pre-migration-20261229T224556.756052Z.sqlite3`. Restore-to-new-file is tested; in-place restore is not implemented.

## Application results

- GUI and API launched on loopback; all existing tabs loaded.
- Per-user Retrosynth app-menu and Desktop entries were installed; launcher behavior and desktop-file validation pass.
- RDKit validation, local name resolution, screening and project persistence passed tested flows.
- AiZynthFinder direct CLI aspirin search solved in 1 step; a corrected app ibuprofen search rendered a real
  3-step route and cancellation worked. This is actual engine output, not independent chemistry validation.
- Synthetic data correctly displayed as sample-only; missing/no-match data remained unknown/not-clearance.
- HTML/CSV/JSON output generation passed tests; actual PDF file output and on-disk browser downloads remain unverified.
- Local-only behavior passed mocked no-network checks. No external research request was sent.
- Doctor and prior launcher checks were recorded; full uninstall and clean installation were not attempted.

## Remaining issues and constraints

1. A real engine-solved route is demonstrated, but reaction classifications are `0.0 Unrecognized` and no independent chemistry validation has been performed.
2. No official, licensed hazard or regulatory data is bundled or authorized; synthetic sample data is not evidence.
3. Dedicated identity-by-CAS lookup, local LLM, live database restore and several requested GUI sections are missing.
4. Research results are not linked to reports; no real online provider call was made.
5. PDF is browser print only; actual PDF file creation/readability and saved-download capture are unverified.
6. Full network-disabled operation, GPU acceleration, stress/OOM behavior, corrupted-database recovery, and clean
   installation/uninstallation are not proven.
7. Local model/stock redistribution terms were not verified; do not redistribute those assets.
8. Root filesystem has only 49 GiB free; avoid large downloads or clean-install experiments without checking space.

## Release readiness

**NOT RELEASE READY.** The app is a tested local research prototype, not a validated synthesis planner or regulatory
screening service. Actual engine route output and GUI rendering are verified, but route chemistry is not independently
validated; official datasets are absent; in-place restore and other reporting/recovery items remain incomplete or
unverified. See `reports/ACCEPTANCE.md` for the phase-specific release gates and evidence.
