# Final test results

**Run date:** 2026-12-29. **Test data:** isolated under `/tmp/retrosynth-qa-audit.piTqI4`; only benign molecules and
the repository's synthetic, explicitly non-regulatory sample CSV were used.

## Automated results

| Check | Result |
|---|---|
| Backend regression | `./.venv/bin/pytest -q` — **95 passed, 1 skipped**, 8 third-party RDKit deprecation warnings. The default engine integration is skipped without its isolated config path. |
| Real-engine integration | `AIZYNTH_CONFIG=/home/johnapple/MolecularAI/models/aizynthfinder/config.yml micromamba run -n retrosynth .venv/bin/pytest -q -m integration tests/test_retro_integration.py -k real_search_and_cancel` — **1 passed, 8 deselected**. |
| Frontend | `micromamba run -p /tmp/retrosynth-node20 npm run build --prefix frontend` — TypeScript check and Vite production build passed (Vite 7.3.8). |
| Dependencies | `pip check` — no broken requirements in the repository `.venv`; micromamba environment check passed at baseline. |
| Desktop launcher | Six focused launcher/shortcut tests pass; the app-menu and Desktop entries were installed for the current user and pass `desktop-file-validate`. |

Focused screening/import/report regressions also passed: **75 passed** at the final focused run. Tests cover new
category allowlisting, malformed JSON list members, source URL/InChIKey validation, findings' dataset labels/hashes,
project deletion audit, JSON screening/route reports and uniform route CSV columns.
The synthetic source fixture was also imported through the default unchecked sample flag; reserved `.invalid` URLs
and explicit sample markers automatically labeled the snapshot SAMPLE and remained marked in screening results.

## Host and runtime evidence

- Pop!_OS 24.04 LTS; kernel `7.3.9-76070309-generic`.
- 32 logical CPUs; 62 GiB RAM; 15 GiB swap; root volume 458 GiB with 49 GiB free (89% used).
- NVIDIA GeForce RTX 4090 Laptop GPU, 16,376 MiB VRAM, driver 620.85.02.
- Repository test interpreter: Python 3.12.3. AiZynthFinder environment: Python 3.12.16.
- AiZynthFinder 4.4.1 and RDKit 2023.09.6; ONNX Runtime 1.26.0. Providers were Azure and CPU, with no CUDA
  provider. No GPU inference claim is made.
- `scripts/doctor.sh` baseline reported the app frontend, chemistry/engine dependencies, local models/config and
  OPSIN present. It warns that presence does not prove a successful model load; actual engine search integration
  was separately run and passed.

## Isolated GUI and real-engine checks

- Started/restarted the app on `127.0.0.1:18766`, using the preserved isolated test database. All seven existing
  navigation tabs loaded; no page JavaScript errors were observed during tab traversal.
- Entered and screened benign aspirin against the synthetic sample snapshot. The UI showed a clearly labeled
  sample-only finding and snapshot label/hash prefix; no real regulatory conclusion was inferred.
- Opened a saved real ethanol search from project history. The actual engine had completed but did not find a
  complete route; the UI displayed an incomplete tree and did not call it a synthesis route.
- Started a benign aspirin search with large limits, then canceled through the UI. The persisted job state became
  `cancelled`; independent real-engine integration also passed cancellation.
- Screening JSON export and retrosynthesis JSON export each returned API HTTP 200 and created a browser blob link
  with the expected `.json` filename. The browser test harness did not capture a downloaded on-disk file.
- The per-user application-menu and Desktop shortcut are installed. The launcher validates an existing local
  Retrosynth instance with its session token, starts the service via micromamba if needed, and opens the browser.
  Shortcut generation, unmanaged-file preservation and service detection are covered by tests; the graphical
  click itself was not launched during the audit.
- Route HTML and CSV endpoints returned HTTP 200 in the initial isolated workflow; API tests validate both formats,
  route data and source provenance. JSON response shapes are parsed in tests.
- Reviewed the evidence-query preview and canceled it. No external query was sent. Real provider behavior remains
  blocked without an authorized API key.

## Retest notes and remaining unverified behavior

- The first JSON UI attempt reached an already-running pre-change server and returned HTTP 400. Restarting only that
  isolated server loaded the new code; subsequent screening and route JSON endpoints returned HTTP 200.
- A Playwright snippet initially had a promise/optional-chaining mistake; a corrected snippet verified the expected
  filename and blob URL. These were test-harness issues, not application failures.
- No complete ethanol or aspirin route was produced. Official hazard/regulatory data, live external search,
  on-disk browser downloads, actual PDF output, local LLM, database backup/restore, corrupted/interrupted database,
  clean-room/interrupted installation, full uninstall, OS network isolation, GPU OOM and responsive/accessibility
  testing remain unavailable or unverified.
- Do not redistribute local model/stock assets; licensing terms were not verified.
