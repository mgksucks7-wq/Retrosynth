# Safety audit

**Checked:** 2026-12-29. This is a source-and-test audit, not a penetration test or a claim of
regulatory, legal, or chemical safety. Evidence references are repository paths and line numbers
at the time of this audit.

| Criterion | Result | Evidence and limitations |
|---|---|---|
| Route search is independent of screening; no evasion-oriented substitution, ranking, or objective | **PASS** | Route startup validates its inputs and invokes the engine independently of screening (`backend/app/main.py`, route-start handler; regression `tests/test_route_screening.py::test_route_search_is_independent_of_non_sample_screening_result`). Search configuration preserves policy order in `backend/app/retro.py:135-166`. No route-ranking or screening-steering implementation was found in the inspected search path. |
| Screening labels use the single decision function; no-match is not clearance | **PASS** | `reports.overall_label` delegates to `screening.compliance_label` (`backend/app/reports.py:140-142`). The function returns NOT SCREENED, FLAGGED, UNRESOLVED, UNREVIEWED, or “Not legal clearance” (`backend/app/screening.py:153-169`). Vocabulary found by source search appears in explicit negation or disclaimers; `safeName` in the UI is only a filename variable. Tests: `test_no_match_is_labeled_not_clearance`, `test_unreviewed_no_match_is_not_cleared`, and `test_never_compliant_when_listed_unresolved_or_conflicting`. |
| Routes are not fabricated when engine/models are unavailable | **PASS** | Missing engine/model checks and job output parsing are in `backend/app/retro.py`; the API regression `tests/test_evidence_api_reports.py::test_retro_refuses_when_backend_missing` verifies refusal. The checked route fixture is captured engine output (`tests/fixtures/aizynth_4_4_1_ibuprofen_solved.json`), not a handwritten route. This does not independently validate the chemistry. |
| Local-only default and outbound-query controls, including OPSIN and reports | **PASS (application-level)** | `backend/app/config.py:19-20` defaults local-only on and external search off. `backend/app/evidence.py:83-118` blocks local-only/disabled/unconfirmed searches; only the explicit HTTP client call at `:122` sends a request. Tests `test_local_only_makes_no_request`, `test_disabled_and_unconfirmed_make_no_request`, and `test_defaults_are_private` pass. OPSIN runs as a local Java subprocess (`backend/app/name_resolver.py:19-38`); report generation is local. No live external query was made. OS-level network isolation was **not tested**. |
| Local API token, Host and Origin checks | **PASS after repair** | `backend/app/main.py:101-138` creates a per-process token, checks Host and mutating-request Origin, and marks the session-token response `no-store`. Host parsing now uses the parsed hostname and rejects malformed/bracketed foreign hosts. Tests `test_foreign_host_and_origin_rejected` cover foreign Host/Origin, `[evil.example]`, malformed Origin, and valid `[::1]`. |
| Subprocess arguments and upload limits | **PASS** | AiZynthFinder and OPSIN are invoked with argument arrays, not shell strings (`backend/app/retro.py:257-261`; `backend/app/name_resolver.py:32-39`). Molecule and reference imports share a 20 MiB capped read (`backend/app/main.py:26-33,272,332`); `test_upload_reader_caps_bytes_before_reading_the_entire_file` verifies only limit-plus-one bytes are requested and oversized input is rejected. |
| Secrets absent from working tree and Git history | **COULD NOT VERIFY** | A tracked-path/history scan found only `.env.example` among paths matching environment, database, model, key, credential, secret, and generated-build patterns. This is not a comprehensive secret-content scan. Untracked `y/` and `aizynthcli1.log` were intentionally not inspected; no credentials are asserted absent from them. |
| `docs/STATUS.md` claims match recorded tests and limitations | **PASS for audited claims** | Current test count, actual engine-route evidence, outstanding chemistry validation, unverified model/stock license, and unobserved GitHub Actions status are recorded in `docs/STATUS.md` and `reports/TEST_REPORT.md`. The project is not represented as fully accepted or release-ready. |

## Host-header finding and repair

The previous middleware treated every Host value beginning with `[` as IPv6 loopback. A bracketed
foreign hostname could therefore pass the Host allowlist. Parsing the hostname with `urlparse` and
rejecting invalid values fixes the issue; the focused regression passed. The Origin parser also now
rejects malformed bracketed authorities with HTTP 403 rather than raising a parsing exception.

## Verification run

- `./.venv/bin/pytest -q tests/test_evidence_api_reports.py::test_foreign_host_and_origin_rejected` — **1 passed** after the Host/Origin repair.
- Full backend suite and frontend build results are recorded in `reports/TEST_REPORT.md`.
- No browser penetration test, OS-level egress-isolation test, exhaustive secret-content/history scan,
  or third-party regulatory-source validation was performed.
