# Final test results

**Run date:** 2026-12-29. **Test data:** isolated under `/tmp/retrosynth-qa-audit.piTqI4`; only benign molecules and
the repository's synthetic, explicitly non-regulatory sample CSV were used.

## Automated results

| Check | Result |
|---|---|
| Backend regression | `./.venv/bin/pytest -q` — **104 passed, 1 skipped**, 8 third-party RDKit deprecation warnings. The default engine integration is skipped without its isolated config path. |
| Real-engine integration | `AIZYNTH_CONFIG=/home/johnapple/MolecularAI/models/aizynthfinder/config.yml micromamba run -n retrosynth .venv/bin/pytest -q -m integration tests/test_retro_integration.py -k real_search_and_cancel` — **1 passed, 8 deselected**. |
| Frontend | `micromamba run -p /tmp/retrosynth-node20 npm run build --prefix frontend` — TypeScript check and Vite production build passed (Vite 7.3.8). |
| Dependencies | `pip check` reports no declared dependency conflicts, but importing repository `.venv` PyArrow 27.0.0 fails: `ImportError: pyarrow requires NumPy 2.0 or newer, found 1.26.4`. The AiZynthFinder environment uses locked PyArrow 19.0.1; its engine integration passed. |
| Desktop launcher | Six focused launcher/shortcut tests pass; the app-menu and Desktop entries were installed for the current user and pass `desktop-file-validate`. |

Focused route parser/screening regressions passed: **17 passed, 1 skipped**. The real solved-route fixture test
checks tree node types, scores, metadata, stock flags and all six molecule locations. Existing route-screening tests
exercise sample-backed listed/conflicting cases, all-unknown and all-no-exact-match cases through the shared
compliance-label function; no-match remains Not clearance. A non-sample LISTED target remains flagged while the
route-start API proceeds independently of that screening result.
The latest focused backup/migration batch passed **6 tests**; manual backup/restore coverage verifies integrity,
preserved data, owner-only permissions, and refusal to overwrite. Upload-limit coverage confirms oversized molecule/reference
files are rejected with HTTP 413 after reading only up to the 20 MiB cap plus one byte.
An earlier focused safety/route/migration batch passed **38 tests**.
The synthetic source fixture was also imported through the default unchecked sample flag; reserved `.invalid` URLs
and explicit sample markers automatically labeled the snapshot SAMPLE and remained marked in screening results.
An isolated smoke check against filtered rows from that same synthetic CSV used only aspirin and ethanol: aspirin
matched one SAMPLE row as LISTED, ethanol matched two SAMPLE rows as CONFLICTING, and their combined label was
FLAGGED. The temporary snapshot was explicitly marked SAMPLE. No real restricted/monitored chemical or official
regulatory dataset was tested, so this is only evidence that the screening plumbing behaves with synthetic fixtures.
Project JSON import tests verify valid molecule restoration, explicit omission of search-history metadata, duplicate
name rejection, and atomic rejection when any included SMILES is invalid.
An isolated Chromium session also exercised the molecule-workspace project import UI with benign ethanol: the
endpoint returned HTTP 200, the new project and CCO / C2H6O record appeared, and the UI stated that saved search
history was not restored. The harness dispatched a browser `File`/`DataTransfer` change event; the native file
picker and export-to-file/import round trip remain unverified. The temporary isolated database was removed.

## Host and runtime evidence

- Pop!_OS 24.04 LTS; kernel `7.3.9-76070309-generic`.
- 32 logical CPUs; 62 GiB RAM; 15 GiB swap; root volume 458 GiB with 49 GiB free (89% used).
- NVIDIA GeForce RTX 4090 Laptop GPU, 16,376 MiB VRAM, driver 620.85.02.
- Repository test interpreter: Python 3.12.3. AiZynthFinder environment: Python 3.12.16.
- AiZynthFinder 4.4.1 and RDKit 2023.09.6; ONNX Runtime 1.26.0. Providers were Azure and CPU, with no CUDA
  provider. No GPU inference claim is made.
- Production SQLite database was Alembic-upgraded from schema version 1 to 2 after a pre-migration backup.
  All 5 historical jobs remain; projects and regulatory reference records remain at 0. Backup:
  `/home/johnapple/MolecularAI/retrosynth.pre-migration-20261229T224556.756052Z.sqlite3`.
- `scripts/doctor.sh` baseline reported the app frontend, chemistry/engine dependencies, local models/config and
  OPSIN present. It warns that presence does not prove a successful model load; actual engine search integration
  was separately run and passed.

## AiZynthFinder root-cause evidence

- Original config direct CLI aspirin: solved, 1 step, 46 routes; `policy_used_counts={"uspto":63}`;
  profiling: 28 expansion calls, 100 iterations, 1027 generated reactants.
- Original config direct CLI ibuprofen: unsolved, `number_of_steps=6`, 147 routes; 555 `uspto` policy uses,
  428 expansion calls, 100 iterations, 4270 generated reactants.
- App-copied config matched the original outside `search`; the app limits were 500 iterations, 120 seconds,
  and 6 transforms. A pre-fix sorted-key copy put `ringbreaker` first and returned aspirin unsolved with 0 steps,
  one route, empty policy counts, one expansion call, and 50 generated reactants.
- Fix: `build_job_config` now writes YAML with `sort_keys=False`. Direct CLI using the corrected copied ibuprofen
  config solved in 3 steps with 745 routes. Raw real output is preserved at
  `/tmp/retrosynth-real-app-86xwbis_/home/jobs/3/output.json.gz`; the repository fixture is trimmed, not invented.

## Isolated GUI and real-engine checks

- Started the app on `127.0.0.1:18767` with an isolated home/database. All seven existing navigation tabs loaded.
  Created a project and saved ibuprofen, ran a real engine search in the project, and reopened the completed job
  from project history.
- The UI reported 746 routes after 35 seconds. Opening Route 1 rendered three reaction nodes and in-stock
  precursors; all reaction classifications displayed `0.0 Unrecognized`, so the route is not chemically validated.
- Screening covered 14 unique compounds across the 8 displayed routes. With no reference records, each was UNKNOWN /
  Not clearance; the UI also disclosed that reagents/solvents absent from engine output were not screened. Status
  and SMILES/formula text filters worked (one of 14 remained for the tested formula query).
- Entered and screened benign aspirin against the synthetic sample snapshot. The UI showed a clearly labeled
  sample-only finding and snapshot label/hash prefix; no real regulatory conclusion was inferred.
- Started a benign aspirin search with large limits, then canceled through the UI. The persisted job state became
  `cancelled`; independent real-engine integration also passed cancellation.
- Route HTML, CSV and JSON exports each returned API HTTP 200 and created browser blob links. No on-disk download
  capture or actual PDF file was verified.
- Project JSON import was exercised in Chromium using an isolated temporary home; the displayed project and benign
  molecule matched the imported payload, and search-history omission was explicit.
- A separate isolated `JobRunner` app-adapter run searched benign aspirin and ibuprofen with the real engine:
  aspirin solved in 1 step (46 routes, 12 parsed trees); ibuprofen solved in 3 steps (742 routes, 8 parsed trees).
  The temporary database was removed after the run. No independent chemical validation was performed.
- The per-user application-menu and Desktop shortcut are installed. The launcher validates an existing local
  Retrosynth instance with its session token, starts the service via micromamba if needed, and opens the browser.
  Shortcut generation, unmanaged-file preservation and service detection are covered by tests; the graphical
  click itself was not launched during the audit.
- Reviewed the evidence-query preview and canceled it. No external query was sent. Real provider behavior remains
  blocked without an authorized API key.

## Retest notes and remaining unverified behavior

- The first JSON UI attempt reached an already-running pre-change server and returned HTTP 400. Restarting only that
  isolated server loaded the new code; subsequent screening and route JSON endpoints returned HTTP 200.
- A Playwright snippet initially had a promise/optional-chaining mistake; a corrected snippet verified the expected
  filename and blob URL. These were test-harness issues, not application failures.
- Post-fix direct CLI ethanol and paracetamol searches each reported a one-step solve using the installed config
  and `uspto` policy; those two targets were not separately searched through the app UI. The engine-generated routes
  have not received independent chemistry validation. Official hazard/regulatory data, live external search,
  on-disk browser downloads, actual PDF output, local LLM, database restore/corruption recovery,
  clean-room/interrupted installation, full uninstall, OS network isolation, GPU OOM and responsive/accessibility
  testing remain unavailable or unverified.
- Do not redistribute local model/stock assets; licensing terms were not verified.
