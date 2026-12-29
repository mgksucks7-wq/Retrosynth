# Acceptance criteria

**Audit date:** 2026-12-29. This table follows the 14-step test sequence requested for the
Retrosynth audit. PASS means evidence was observed; it does not imply chemical, regulatory, or
release validation beyond the stated scope.

| # | Acceptance criterion | Result | Evidence / limitation |
|---:|---|---|---|
| 1 | Establish a baseline before repairs | **PASS** | Baseline QA artifacts and prior test output are recorded in `QA/TEST_RESULTS.md` and `QA/FAILURES.md`. |
| 2 | Audit application source, backend, frontend, chemistry, schema, configuration, screening, reports, installers, launchers, and tests | **PASS** | Repository audit and traceability are recorded in `QA/REQUIREMENTS_TRACEABILITY.md`; safety findings in `reports/SAFETY_AUDIT.md`. Not every line received a formal code review. |
| 3 | Audit database contents and distinguish sample data from real reference data | **PASS** | Production database was inspected read-only before migration: 5 jobs, 0 projects, and 0 reference records. Synthetic sample rows are marked and guarded; no authoritative source data is installed. |
| 4 | Fix critical defects identified in the audit | **PASS** | Fixed AiZynthFinder policy-order loss, screening-dependent route-start gate, automatic schema upgrade/backup, bounded upload reads, bracketed foreign Host validation, and added safe project JSON molecule import. Regression tests pass. |
| 5 | Run backend unit/regression tests | **PASS** | Latest `./.venv/bin/pytest -q`: **104 passed, 1 skipped**, 8 third-party RDKit deprecation warnings. |
| 6 | Run backend integration tests | **PASS** | Configured AiZynthFinder integration passed separately (1 passed, 8 deselected); project migration and route parser/screening tests are included in the backend suite. |
| 7 | Run actual chemistry engine searches on benign targets | **PASS (limited targets)** | Direct CLI aspirin, ethanol, and paracetamol reported one-step solves; isolated app-adapter searches solved aspirin in 1 step and ibuprofen in 3; browser rendered a real 3-step ibuprofen route. Ethanol/paracetamol post-fix checks were CLI-only; route chemistry is not independently validated. |
| 8 | Verify screening behavior and non-clearance labels | **PASS (synthetic fixtures)** | Listed, conflicting, unknown, and no-exact-match cases exercise the shared `screening.compliance_label`; no-match stays Not clearance. No real regulatory dataset is available. |
| 9 | Verify regulatory matching and source quality | **PARTIAL** | Matching/provenance/sample isolation are tested. Official regulatory/hazard sources, coverage, and freshness are unavailable; sample data is not evidence. |
| 10 | Verify report generation and provenance | **PASS (HTML/CSV/JSON)** | API tests verify escaped HTML, CSV shape, JSON structure, source snapshot labels/hashes, and disclaimers. Browser observed HTTP 200/blob links. Actual saved download files, PDF output, and linked external research are unverified or missing. |
| 11 | Exercise the GUI | **PASS (observed workflows)** | Browser exercised a real route tree, project save/reopen/import, route screening/filter, cancellation, and report export. Project import used a browser-dispatched file event; native file picker, responsive/accessibility checks, actual PDF, and on-disk downloads are untested. |
| 12 | Verify offline/local-only behavior | **PARTIAL** | Unit/API tests prove local-only and unconfirmed search make no provider request; OPSIN is local. OS-level network-disabled end-to-end operation was not tested. |
| 13 | Exercise end-to-end workflow | **PASS (one benign target)** | Browser workflow saved ibuprofen, ran/reopened a real 3-step engine job, screened observed route compounds, filtered results, and requested HTML/CSV/JSON reports. Unknown compounds remained Not clearance. |
| 14 | Repeat checks after repairs and assess release readiness | **PASS (checks); NOT RELEASE READY** | Latest full backend suite and frontend build passed. See `docs/STATUS.md`, `reports/TEST_REPORT.md`, and `reports/SAFETY_AUDIT.md`. Outstanding release gaps include authoritative data, independent route validation, live database recovery, real provider checks, full offline proof, license verification for model/stock assets, and untested acceptance items. |

## Release artifact

The versioned source ZIP is generated from committed `HEAD` at
`/home/johnapple/retroisythn/retrosynth-0.2.0.zip`. It excludes local models, stock files,
databases, secrets, and generated `frontend/dist/`. The archive is source-only and does not
indicate release readiness.
