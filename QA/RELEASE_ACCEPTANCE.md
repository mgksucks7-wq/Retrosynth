# Release acceptance

**Decision: NOT RELEASE READY**

## Gate summary

| Gate | Result | Evidence |
|---|---|---|
| Application build and backend regression | Pass | 102 passed, 1 expected default integration skip; frontend type-check/build passed |
| Actual chemistry/retrosynthesis engine | Partial | Aspirin solved in direct CLI and ibuprofen rendered a real 3-step app route; route chemistry remains unvalidated and not all targets were rerun |
| Screening behavior and safety wording | Pass for software logic | Synthetic-fixture tests cover exact/possible/conflict/unknown/no-match; no status implies safety or legal clearance |
| Authoritative data coverage | Not met | No official hazard/regulatory dataset was supplied or imported; sample records are fabricated test data only |
| HTML/CSV/JSON reports | Pass for generated responses | API tests validate shapes/content/provenance; browser verifies JSON blob links, not saved file contents |
| PDF report | Not met | Browser print path exists; actual PDF generation/readability not verified |
| Live research | Blocked | No authorized API key or user authorization for an external query; report linkage is absent |
| Installation/launcher/diagnostics | Partial | Existing host install and diagnostics were exercised; clean/interrupted install and full uninstall were not |
| Offline/GPU/performance | Partial | Local app/engine behavior and local-only guards work; full network isolation and GPU inference are not proven |
| Database recovery | Partial | Manual integrity-checked backup and restore-to-new-file tested; live restore and corruption/interrupted-update recovery remain unverified |

## Conditions before release

1. Independently validate the observed engine-generated route chemistry, rerun remaining benign targets, and document
   outcomes without treating an engine-solved result as chemical validation.
2. Obtain and validate appropriately licensed, authoritative hazard/regulatory sources; record source coverage,
   version and freshness. Synthetic sample rows cannot support real screening.
3. Decide and implement a report delivery path that can be verified as an actual PDF file, or formally limit the
   product to browser print and remove any implication of direct PDF generation.
4. Implement or formally exclude report-linked research evidence, live database restore, CAS identity lookup and
   the other missing workstation sections.
5. Test clean installation, recoverability, full offline mode, database corruption/restore, responsive behavior and
   saved report downloads in an isolated environment.

The code is a local research prototype with useful tested chemistry, screening, persistence, search and report
workflows. It is not a validated synthesis planner, regulatory service or safety determination.
