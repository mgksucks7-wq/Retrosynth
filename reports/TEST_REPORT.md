# Test report

## Latest verification

Generated: 2026-12-29  |  Pop!_OS 24.04  |  Python 3.12.16
AiZynthFinder 4.4.1  |  NumPy 1.26.4  |  PyArrow 19.0.1  |  Node.js 20

Backend: `./.venv/bin/pytest -q` -> **104 passed, 1 skipped** (8 third-party RDKit deprecation warnings; the real-engine test is separately run with the engine
environment and model config available).
The test suite passes, but the repository `.venv` is not a clean engine runtime: importing its installed PyArrow
27.0.0 fails with `ImportError: pyarrow requires NumPy 2.0 or newer, found 1.26.4`. The AiZynthFinder environment
uses the locked PyArrow 19.0.1 and imports successfully; real engine integration runs there.
Real integration: `AIZYNTH_CONFIG=/home/johnapple/MolecularAI/models/aizynthfinder/config.yml micromamba run -n retrosynth .venv/bin/pytest -q -m integration tests/test_retro_integration.py -k real_search_and_cancel`
-> **1 passed, 8 deselected**. This ran a configured-stock search, a user-starter-only custom-stock search, and
verified process-group cancellation.
Frontend: `micromamba run -p /tmp/retrosynth-node20 npm run build --prefix frontend` -> passed; full `npm audit` after the Vite upgrade -> 0 vulnerabilities.
The current full-suite run also verified that molecule and reference uploads are rejected above 20 MiB without reading the full payload. Focused backup/migration tests passed **6 tests**, covering backup and restore-to-new-file integrity, preservation, permissions, no-overwrite behavior, and Alembic migration backup.
Real route diagnosis: original config direct CLI aspirin -> `is_solved=true`, 1 step, 46 routes,
`policy_used_counts={"uspto":63}`, profiling `expansion_calls=28`, `iterations=100`,
`reactants_generations=1027`. Original config ibuprofen -> unsolved at 100 iterations, 147 routes,
`number_of_steps=6`, `policy_used_counts={"uspto":555}`, `expansion_calls=428`,
`reactants_generations=4270`. The app copy matched the original outside the explicit search limits
(`iteration_limit=500`, `time_limit=120`, `max_transforms=6`). Reproducing the old sorted YAML order on aspirin
returned `is_solved=false`, 0 steps, 1 route, empty policy counts, one expansion call, and 50 reactants.
AiZynthFinder chooses the first configured expansion policy by default; `yaml.safe_dump` sorting put ringbreaker
first. `build_job_config` now preserves the original `uspto`, `ringbreaker` order. Direct CLI with the corrected
app config solved ibuprofen in 3 steps and 745 routes. A separate local browser run completed in 35 seconds with
746 routes and rendered a three-reaction tree. This confirms actual engine output only; it is not independent
chemical validation.
Post-fix direct CLI retests used `micromamba run -n retrosynth aizynthcli` with the installed
`~/MolecularAI/models/aizynthfinder/config.yml` and `.smi` input files. Ethanol (`CCO`) returned
`is_solved=true`, 1 step, 11 routes, `policy_used_counts={"uspto":14}`, and profiling
`expansion_calls=7`, `reactants_generations=262`, `iterations=100` in 1.11 seconds. Paracetamol
(`CC(=O)Nc1ccc(O)cc1`) returned `is_solved=true`, 1 step, 46 routes,
`policy_used_counts={"uspto":73}`, and profiling `expansion_calls=33`,
`reactants_generations=479`, `iterations=100` in 1.68 seconds. Both logs showed the expected `uspto`
policy selected and output saved successfully. These were direct CLI checks, not app UI searches or independent
chemical validation.
An isolated app-adapter check used `JobRunner` with a temporary data home and the local AiZynthFinder 4.4.1
environment. Aspirin with 100 iterations returned `is_solved=true`, 1 step, 46 routes, 63 `uspto` uses,
28 expansion calls, 1,027 generated reactants, and 12 parsed trees in 2.57 seconds. Ibuprofen with 500
iterations returned `is_solved=true`, 3 steps, 742 routes, 2,625 `uspto` uses, 1,960 expansion calls,
16,721 generated reactants, and 8 parsed trees in 40.25 seconds. The temporary database was removed at exit.
These adapter results and the previously observed browser tree are genuine model outputs, not independent
chemical validation.
Offline name conversion: OPSIN 2.10.0 jar checksum verified and installed under `~/MolecularAI/tools/opsin`;
the API and browser UI converted `ethanol` and `aspirin` locally to RDKit-valid SMILES. Retrosynthesis now also
resolves supported plaintext target names locally when submitted directly. Unsupported names return HTTP 422; no
external lookup is made. The installer and doctor script syntax checks passed.
Projects: API tests cover project creation, duplicate/blank-name rejection, saving and listing molecules, atomic
project JSON molecule import (search history is reported but not recreated), and deleting a project while preserving
its saved records and route-job history; Alembic tests confirm v1-to-current
migration, preservation of existing jobs, a version-1 backup with mode `0600`, and current revision stamping for
fresh databases. In the browser, an ibuprofen molecule and project were saved, a real
search was run in that project, and the completed search was reopened from project history. The search displayed
746 routes; opening Route 1 rendered three reaction nodes. The route screen enumerated 14 unique compounds across
the 8 displayed routes; with no reference records, all were UNKNOWN / Not clearance. Status and text filters
reduced the view to the expected single matching compound.
An additional isolated Chromium session imported a JSON project containing benign ethanol through the molecule-workspace
file input. The import endpoint returned HTTP 200; the UI displayed the new project, its CCO / C2H6O molecule row,
and the message that one saved search entry was not restored. The file input change was dispatched using a browser
`File`/`DataTransfer` object; native file-picker behavior and an export-to-file/import round trip were not tested.
The API and Vite servers used an isolated temporary data directory, which was removed after the test.
Dependency lock: regenerated from the installed Python 3.12 environment and installed in an isolated Python 3.12
virtualenv; `pip check` reports no broken requirements. PyArrow pins to 19.0.1 alongside NumPy 1.26.4.
The API integration test verifies `stock_info` identifies a submitted stock as `user_starters`; omitting the list
uses the configured catalog. Local SMI upload was manually tested in the browser; CSV/SDF/MOL upload is implemented
and type-checked but not separately browser-tested. Screening route API tests use the repository SAMPLE dataset
for listed and conflicting cases, plus all-unknown and all-no-exact-match cases; all use the shared
`screening.compliance_label` path and no-match remains Not clearance.
An additional isolated SAMPLE-only check screened the permitted aspirin and ethanol structures against filtered
rows from that fixture: aspirin was LISTED, ethanol was CONFLICTING, and the combined result was FLAGGED. These are
synthetic test classifications, not evidence about real restricted substances; no official dataset was present or
queried.
The API regression also confirms a non-sample LISTED target stays visibly flagged while retrosynthesis can start
independently of that screening result.
The real output parser is covered by a trimmed, captured ibuprofen route fixture. Tests check its real `mol` and
`reaction` tree nodes, stock flags, scores, metadata, and the locations of all six molecules. Screening and route JSON reports include source snapshot
labels and SHA-256 values; the API tests parse both output types, and the isolated browser generated report blob links.
During the browser run the HTML, CSV and JSON route report endpoints each returned HTTP 200 and created `blob:`
links. An on-disk browser download and actual PDF file were not verified.
The per-user clickable desktop launcher is installed and desktop-file validation passes; its startup/reuse behavior
is covered by six focused tests.
Model/stock assets are installed locally. The AiZynthFinder code is MIT; separate model/stock asset terms could not
be verified, so assets are not redistributed. Browser print-to-PDF controls and print CSS are implemented; actual
browser PDF output is not automated. The API intentionally does not return a PDF.

The dated test listing below is historical (2026-12-28) and is retained as provenance, not the current test result.

Generated: 2026-12-28T22:21:04Z  |  Python 3.13.18  |  rdkit 2026.09.3
Environment: cloud sandbox (not Pop!_OS, no GPU, no AiZynthFinder, no models).

## pytest
```
tests/test_chem_and_screening.py::test_valid_benign_structures PASSED   
tests/test_chem_and_screening.py::test_malformed_rejected[] PASSED      
tests/test_chem_and_screening.py::test_malformed_rejected[   ] PASSED   
tests/test_chem_and_screening.py::test_malformed_rejected[C(C] PASSED   
tests/test_chem_and_screening.py::test_malformed_rejected[not a smiles] PASSED
tests/test_chem_and_screening.py::test_malformed_rejected[c1ccccc] PASSED
tests/test_chem_and_screening.py::test_malformed_rejected[CCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCC] PASSED
tests/test_chem_and_screening.py::test_normalization_is_reported_not_applied PASSED
tests/test_chem_and_screening.py::test_sdf_and_mol_import PASSED        
tests/test_chem_and_screening.py::test_empty_reference_is_unknown_not_safe PASSED
tests/test_chem_and_screening.py::test_exact_inchikey_and_cas_match PASSED
tests/test_chem_and_screening.py::test_source_identifier_match PASSED   
tests/test_chem_and_screening.py::test_name_only_is_possible_never_listed PASSED
tests/test_chem_and_screening.py::test_conflicting_records PASSED       
tests/test_chem_and_screening.py::test_no_match_is_labeled_not_clearance PASSED
tests/test_chem_and_screening.py::test_inactive_snapshot_not_used PASSED
tests/test_chem_and_screening.py::test_never_compliant_when_listed_unresolved_or_conflicting[statuses0] PASSED
tests/test_chem_and_screening.py::test_never_compliant_when_listed_unresolved_or_conflicting[statuses1] PASSED
tests/test_chem_and_screening.py::test_never_compliant_when_listed_unresolved_or_conflicting[statuses2] PASSED
tests/test_chem_and_screening.py::test_never_compliant_when_listed_unresolved_or_conflicting[statuses3] PASSED
tests/test_chem_and_screening.py::test_never_compliant_when_listed_unresolved_or_conflicting[statuses4] PASSED
tests/test_chem_and_screening.py::test_never_compliant_when_listed_unresolved_or_conflicting[statuses5] PASSED
tests/test_chem_and_screening.py::test_never_compliant_when_listed_unresolved_or_conflicting[statuses6] PASSED
tests/test_chem_and_screening.py::test_never_compliant_when_listed_unresolved_or_conflicting[statuses7] PASSED
tests/test_chem_and_screening.py::test_unreviewed_no_match_is_not_cleared PASSED
tests/test_chem_and_screening.py::test_import_rejects_missing_provenance_all_or_nothing PASSED
tests/test_chem_and_screening.py::test_import_dedupes_and_records_checksum PASSED
tests/test_chem_and_screening.py::test_cas_checksum PASSED              
tests/test_evidence_api_reports.py::test_official_allowlist_is_by_domain_not_lookalike PASSED
tests/test_evidence_api_reports.py::test_search_records_url_timestamp_provider PASSED
tests/test_evidence_api_reports.py::test_cache_prevents_second_request PASSED
tests/test_evidence_api_reports.py::test_local_only_makes_no_request PASSED
tests/test_evidence_api_reports.py::test_disabled_and_unconfirmed_make_no_request PASSED
tests/test_evidence_api_reports.py::test_provider_errors_handled[resp0-Rate limited] PASSED
tests/test_evidence_api_reports.py::test_provider_errors_handled[resp1-API key] PASSED
tests/test_evidence_api_reports.py::test_provider_errors_handled[resp2-HTTP 500] PASSED
tests/test_evidence_api_reports.py::test_provider_errors_handled[resp3-invalid JSON] PASSED
tests/test_evidence_api_reports.py::test_timeout_and_missing_key PASSED 
tests/test_evidence_api_reports.py::test_defaults_are_private PASSED    
tests/test_evidence_api_reports.py::test_foreign_host_and_origin_rejected PASSED
tests/test_evidence_api_reports.py::test_validate_endpoint_and_save PASSED
tests/test_evidence_api_reports.py::test_screen_flow_via_api PASSED     
tests/test_evidence_api_reports.py::test_review_unlocks_only_the_unreviewed_label PASSED
tests/test_evidence_api_reports.py::test_bad_reference_upload_rejected PASSED
tests/test_evidence_api_reports.py::test_settings_change_is_audited_and_persisted PASSED
tests/test_evidence_api_reports.py::test_retro_refuses_when_backend_missing PASSED
tests/test_evidence_api_reports.py::test_reports_reproducible_and_escaped PASSED
tests/test_retro_integration.py::test_diagnostics_report_missing_accurately PASSED
tests/test_retro_integration.py::test_missing_model_file_detected PASSED
tests/test_retro_integration.py::test_limits_validated PASSED           
tests/test_retro_integration.py::test_real_search_and_cancel SKIPPED    
SKIPPED [1] tests/test_retro_integration.py:43: AiZynthFinder/models not installed: aizynthcli not found on PATH. Install AiZynthFinder in the app environment (see docs/INSTALL.md). Python 3.10-3.12 is required. AiZynthFinder config not found at /tmp/pytest-of-root/pytest-1/test_real_search_and_cancel0/home/models/aizynthfinder/config.yml. Run scripts/download_models.sh (uses the official `download_public_data` command).
======================== 50 passed, 1 skipped in 1.20s =========================
```

## UI smoke test (headless Chromium against the real server, empty data dir)
Dashboard loads; molecule validation returns formula/InChIKey/SVG; screening with no reference data shows
`UNKNOWN - Not clearance`; retrosynthesis run is refused with the missing-backend message (HTTP 503, no
routes fabricated); evidence tab shows the local-only warning. Not automated in the repo.

## Not tested or incomplete
* Full environment removal via `uninstall.sh` (the cancellation path was tested); actual browser-produced PDF output.
* App UI searches for ethanol/paracetamol after the policy-order fix; direct CLI reports one-step solves, but app
  behavior for those targets and independent chemistry validity remain unverified.
* End-to-end UI flows for route cancellation/failure and actual browser-produced PDF output.
* Real Brave Search API calls (mocked HTTP only); OS keyring UI in a real desktop session.
* Browser-generated PDF output, export-to-file/project-import round trip, CI execution
  on GitHub, and release ZIP.
* ASKCOS/LARC licensing/model evaluation.
