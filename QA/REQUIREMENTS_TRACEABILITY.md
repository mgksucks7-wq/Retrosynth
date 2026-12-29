# Requirements traceability

Source: the read-only user-provided "Molecular AI Workstation — Autopilot Full Requirements Audit" attachment. Each
ID is one traceable acceptance criterion; related subchecks are grouped in the requirement cell and enumerated by the
source specification part. Counts in the final report count IDs, not individual examples within grouped cells.

Status definitions: **PASS** = actually exercised successfully; **PARTIAL** = meaningful working subset, with explicit
gaps; **FAIL** = exercised and failed without repair; **MISSING** = feature absent; **BLOCKED** = external or safety
boundary prevents testing; **UNVERIFIED** = evidence is insufficient.

| ID | Requirement / testable checks | Evidence and implementation | Status |
|---|---|---|---|
| ENV-01 | Detect target OS and report CPU, RAM, disk/free space | Pop!_OS 24.04, kernel, 32 CPUs, 62 GiB RAM, 458 GiB disk / 49 GiB free captured in baseline | PASS |
| ENV-02 | Detect GPU model, VRAM and driver | `nvidia-smi`: RTX 4090 Laptop, 16,376 MiB, driver 620.85.02; dashboard reports same | PASS |
| ENV-03 | Establish CUDA provider and GPU inference behavior | ONNX Runtime providers reported Azure and CPU, no CUDA; AiZynthFinder execution is not proven to use GPU | PARTIAL |
| ENV-04 | Check Python environments, dependencies and integrity | Python 3.12.3 project venv; separate micromamba engine environment; `.venv` PyArrow 27.0.0 import fails against NumPy 1.26.4, while engine environment uses locked PyArrow 19.0.1 | PARTIAL |
| ENV-05 | Verify installation does not alter system CUDA or driver | No driver/CUDA changes were made during this audit; installer was not run in a clean privileged environment | PARTIAL |
| ENV-06 | Preserve unrelated user files and worktree changes | Pre-existing untracked `y/` was left untouched; audit data is under `/tmp`; no cleanup of user files | PASS |
| ENV-07 | Confirm local-only binding and reject foreign origins | Isolated server bound to 127.0.0.1; Host/Origin and token checks tested in API suite | PASS |
| MOL-01 | Validate benign SMILES, invalid/empty/whitespace input, charge, rings, aromaticity, stereochemistry and mixtures | RDKit unit/API tests plus isolated GUI checks; failures returned explicit errors and mixture fragments preserved | PASS |
| MOL-02 | Canonicalize and return formula, molecular weight, InChIKey and structure preview | Unit/API tests and browser molecule validation for aspirin, ethanol, alanine and sodium acetate | PASS |
| MOL-03 | Import valid/invalid SDF and MOL structures; test empty, multiple, malformed, encoding and unsupported records | Valid MOL/SDF and malformed MOL tested; empty/multiple/encoding edge cases not fully exercised in UI | PARTIAL |
| MOL-04 | Resolve known/unknown names locally; reject unsupported identity rather than guessing | OPSIN/alias resolution tested by API and UI; unsupported names fail explicitly with no network request | PASS |
| MOL-05 | Validate CAS syntax/checksum and preserve it in screening | Valid and invalid checksum tests and API rejection test | PASS |
| MOL-06 | CAS-only identification, ambiguous identity and multi-source identity resolution | No dedicated identity lookup service or conflict-resolution workflow | MISSING |
| ENG-01 | Use real RDKit for parsing, identifiers, formula, molecular weight and structure output | Unit/API tests run against installed RDKit | PASS |
| ENG-02 | Generate fingerprints where implemented | Fingerprint feature is not exposed by the app; not required by a current user workflow | MISSING |
| ENG-03 | Verify actual AiZynthFinder import, local model/config availability, initialization and CLI execution | Real configured-engine integration passed; local model/config files and engine version detected | PASS |
| ENG-04 | Run a benign target search and report actual completion/results | Direct CLI aspirin, ethanol, and paracetamol each reported one-step solves; isolated `JobRunner` app-adapter runs solved aspirin in 1 step and ibuprofen in 3; browser UI ibuprofen showed a 3-step route. Post-fix ethanol/paracetamol checks were direct CLI only | PASS |
| ENG-05 | Parse actual engine output and display actual route trees/intermediate molecules | Captured real 3-step output; fixture tests verify 6 molecule nodes, 3 reaction nodes, metadata/scores/stock flags and all molecule paths; browser rendered 3 reactions | PASS |
| ENG-06 | Persist/reopen searches and expose status, limits, configuration and engine provenance | Project history reopened in browser; API and UI expose job status/config; route report includes engine/version | PASS |
| ENG-07 | Show useful live progress, route depth, handle timeout and cancellation | Queued/running status and cancellation worked in browser and real integration; engine has no progress feed; timeout not separately proven | PARTIAL |
| ENG-08 | Avoid fake/exhaustive claims; disclose heuristic scores and incomplete results | UI says scores are heuristics, incomplete trees are labeled, and no route is claimed for empty output | PASS |
| HAZ-01 | Validate CSV/JSON imports, required provenance, identifiers, URLs, duplicates, hashes, snapshots and rollback | Import tests cover all-or-nothing failures, duplicates, checksum/snapshot rollback, malformed JSON/URL/InChIKey validation, and automatic SAMPLE labeling for explicit markers and reserved `.invalid` domains | PASS |
| HAZ-02 | Match exact structure/InChIKey, CAS and source ID; handle name-only, conflict, no-match and missing data | Unit/API/route tests cover each status and prevent name-only LISTED results | PASS |
| HAZ-03 | Accept carcinogenicity, mutagenicity, reproductive/developmental toxicity, acute/chronic/environmental toxicity, irritation, sensitization, flammability and corrosivity categories | Expanded allowlist and parametrized category tests | PASS |
| HAZ-04 | Include identity, classification, source/evidence, URL, retrieval date, dataset version, uncertainty and limitations | UI, HTML/CSV/JSON expose identity, evidence quality, source and snapshot label/hash; limitations are explicit; uncertainty is represented indirectly, not as a dedicated field | PARTIAL |
| HAZ-05 | Use authoritative hazard data and show source coverage/freshness | No official dataset ships or was imported; only clearly labeled synthetic test rows were used | PARTIAL |
| HAZ-06 | Missing data must remain UNKNOWN/NO MATCH and never imply safety/non-carcinogenicity | Unit/API/report assertions verify UNKNOWN/not-clearance wording and no false clearance labels | PASS |
| REG-01 | Load, match and display exact, possible, conflicting, missing and nonmatching records with jurisdiction/source | Synthetic fixture and API/browser tests cover matching and conflict behavior | PASS |
| REG-02 | Preserve screening history, retrieval date, source version, limitations and no-clearance language | Persisted screening records; report provenance added and tested; labels remain non-certifying | PASS |
| REG-03 | Validate current official/DEA/jurisdiction-specific regulatory data and coverage | No authoritative regulatory dataset provided; source freshness and coverage cannot be independently established | PARTIAL |
| REG-04 | Keep route search independent of screening results; preserve separate screening flags and non-clearance labels | Regression test keeps exact non-sample target screening as LISTED while the route-start API proceeds independently; route reports still use `screening.compliance_label` | PASS |
| WEB-01 | Test research enabled/disabled, local-only and explicit user confirmation without hidden molecule uploads | Mocked provider tests and isolated GUI preview; local-only test proves no transport request | PASS |
| WEB-02 | Handle missing/invalid keys, timeout, provider errors, empty results, duplicate/source URL cases | Mock transport covers missing key, timeout, auth/provider errors, malformed responses, allowlist and caching | PASS |
| WEB-03 | Exercise real external service and independently verify live result accuracy | No API key or user authorization for a real request; no external query sent | BLOCKED |
| WEB-04 | Attach research evidence to reports and separate verified facts from snippets | Search results are explicitly leads; report APIs state research evidence is not linked | MISSING |
| AI-01 | Load/infer with a local LLM; validate CPU/GPU fallback, memory, context and hallucination safeguards | No local LLM or assistant feature is implemented | MISSING |
| AI-02 | Keep chemistry and screening usable without a local LLM | No LLM dependency; backend, GUI and tests run without one | PASS |
| GUI-01 | Launch app and navigate Dashboard, Molecule, Retrosynthesis, Screening, Evidence, Data and Settings | All seven existing tabs navigated in the isolated browser; no page errors observed | PASS |
| GUI-02 | Provide dedicated Identification, Route Viewer, Research Assistant, Reports, Database Manager, Diagnostics and About areas | The app has seven tabs; those dedicated sections are not implemented (diagnostics is a button within Retrosynthesis) | MISSING |
| GUI-03 | Exercise validation/errors, persistent data, settings, search status and cancellation | Browser checks exercised these flows; actual live search cancel reached `cancelled` state | PASS |
| GUI-04 | Exercise all report downloads and print-to-PDF | Browser HTML/CSV/JSON route exports each returned HTTP 200 and created blob links; saved file and actual PDF output not captured | PARTIAL |
| GUI-05 | Verify responsive layout, accessibility and every button across viewport/device sizes | No systematic viewport, keyboard or screen-reader test was performed | UNVERIFIED |
| GUI-06 | Provide a clickable desktop/app-menu launcher that starts the local server and opens the UI | Per-user app-menu/Desktop shortcuts installed and validated; launcher server-detection and shortcut lifecycle tests pass; graphical click-through not separately launched | PARTIAL |
| DB-01 | Initialize schema, persist records/jobs, migrate and preserve project records on deletion | Project lifecycle/deletion and JSON molecule import tests pass; Alembic v1-to-current upgrade preserves jobs, verifies the pre-migration backup, and stamps fresh DBs | PASS |
| DB-02 | Verify transactional import, duplicate handling, provenance snapshots and rollback | Unit/API tests cover all-or-nothing imports, duplicate records, hashes and activate/deactivate | PASS |
| DB-03 | Back up/restore, handle corrupted database and interrupted updates | Manual non-overwriting backup and restore-to-new-file are tested for integrity, data preservation, and owner-only permissions; in-place restore, corruption recovery, and interrupted-write behavior remain unverified | PARTIAL |
| DB-04 | Audit changes to settings, data and projects without storing secrets | Settings/key and reference import audit tests pass; project deletion now writes an audit event | PASS |
| REP-01 | Generate escaped HTML with inputs, identifiers, findings, sources and limitations | HTML report API and escaping/disclaimer/source/provenance tests pass | PASS |
| REP-02 | Generate parseable screening and route CSV with evidence and snapshot provenance | `csv.DictReader` regression checks verify row widths, source fields and dataset hash | PASS |
| REP-03 | Generate valid JSON screening and route reports with engine/config/version metadata | JSON API tests validate parsed shape; browser API returned 200 and created `screening-report.json` blob link | PASS |
| REP-04 | Generate and read a PDF report | UI uses browser print/Save as PDF; actual PDF generation/file readability not automated | PARTIAL |
| REP-05 | Include research evidence, all relevant datasets, uncertainty, limitations, generation date and avoid secrets/unsupported claims | Reports include dates, disclaimers, versions, snapshot data and explicit research-evidence omission; linked evidence and dedicated uncertainty field remain absent | PARTIAL |
| OFF-01 | Run GUI, RDKit, projects, reports and local screening without network | Local-only path and mocked no-network tests pass; full OS network-disabled end-to-end was not run | PARTIAL |
| OFF-02 | Run local engine/models without remote service | Local AiZynthFinder search passed with installed assets; no network call needed by the engine adapter | PASS |
| OFF-03 | Report online research unavailable without crashing while preserving local functions | Blocked/local-only API behavior tested; fully disconnected browser session not tested | PARTIAL |
| GPU-01 | Detect GPU, VRAM and driver | Dashboard and `nvidia-smi` provide the expected device data | PASS |
| GPU-02 | Verify supported GPU inference or CPU fallback without claiming unsupported acceleration | AiZynthFinder search works; CUDA provider absent and no engine GPU use claim is made | PARTIAL |
| GPU-03 | Measure performance, memory pressure, OOM behavior and resource-limit stability | Search limits/cancellation tested; stress/OOM/memory pressure not exercised | UNVERIFIED |
| SEC-01 | Restrict API to loopback, authenticate API calls and reject hostile Host/Origin | API token, Host and Origin regression tests pass; launcher binds 127.0.0.1 | PASS |
| SEC-02 | Prevent automatic network upload and require confirmed research query | local-only/no-request tests and GUI preview reviewed; no live query was issued | PASS |
| SEC-03 | Protect API keys from responses/audit logs and store through OS keyring | Keyring success/failure tests verify no returned or logged secret | PASS |
| SEC-04 | Validate uploads, sizes, identifiers and safe path behavior | Size limits and reference import hardening tested; all malformed molecule encodings/paths not independently exercised | PARTIAL |
| INST-01 | Install/launch/doctor on target OS and verify dependency integrity | Prior host installation and launch checks, doctor and frontend build passed; repository `.venv` has a PyArrow/NumPy import mismatch | PARTIAL |
| INST-02 | Detect missing engine/model/dependencies clearly | Doctor and diagnostics missing-file tests return explicit readiness errors; real model run also passed | PASS |
| INST-03 | Fresh isolated/repeated/low-disk/interrupted install and recoverability | No clean-room install or interruption simulation in this audit; current root has 49 GiB free (89% used) | BLOCKED |
| INST-04 | Verify uninstall preserves user data by default | Full uninstall not run to avoid changing/deleting host environment; cancellation path was previously tested | UNVERIFIED |
| E2E-01 | Run benign target → validate → search → screen → save/reopen with actual engine | Browser saved ibuprofen to a project, ran and reopened a real 3-step route, screened 14 unique compounds as UNKNOWN / Not clearance, and verified filters | PASS |
| E2E-02 | Export mutually consistent PDF, HTML, JSON and CSV reports and confirm evidence/version provenance | HTML/CSV/JSON API and provenance tested; PDF file capture and research-to-report linkage unavailable | PARTIAL |
| E2E-03 | Perform optional live research, verify external evidence and complete all release gates | Live query unavailable without API key/authorization; several major requested features remain absent | BLOCKED |
| AUD-01 | Establish a pre-change baseline and rerun focused/full regression suites after repairs | Baseline is recorded separately; final backend, frontend and real-engine commands were rerun | PASS |
| AUD-02 | Create persistent traceability, test plan, baseline, failures, results, release and final acceptance records | All seven required QA artifacts are in this directory | PASS |
