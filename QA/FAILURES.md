# Audit findings and failures

No baseline test failed. The following gaps were found during requirement verification; closed items were repaired
and tested. Remaining limitations are not represented as successful behavior.

| ID | Finding / root cause | Repair and retest | Final status |
|---|---|---|---|
| F-01 | Supported hazard category allowlist omitted reproductive/developmental toxicity, irritation, sensitization, corrosivity and environmental toxicity. | Added the missing vocabulary; parametrized category tests pass. | Fixed |
| F-02 | Screening matches retained the source record but not its snapshot label/hash, so outputs could not identify the exact dataset version. | Attach snapshot provenance to every match; HTML/CSV/JSON and UI expose it; tests assert label and 64-character hash. | Fixed |
| F-03 | Screening/route report API and UI had no JSON format. | Added validated JSON response shapes and UI export buttons; API tests parse screening and route output, and browser verifies a 200 response plus blob link. | Fixed |
| F-04 | Reference JSON assumed every list member was an object; source URL validation accepted prefix lookalikes/credentials; InChIKey validation checked separators/length only. | Reject non-object list members, require absolute credential-free HTTP(S) URL and full InChIKey pattern; regression tests pass. | Fixed |
| F-05 | Project deletion preserved molecule/search records but did not append an audit event. | Add `project_deleted` audit row with project ID and preservation counts; lifecycle test passes. | Fixed |
| F-06 | Route-screen UI appended punctuation to a label that already ended in a period, producing a double period. | Removed the duplicate punctuation. | Fixed |
| F-07 | Real benign searches completed but did not find a synthesis route (ethanol and aspirin yielded target-only trees). | No route was fabricated; display remains explicitly incomplete. Likely model/stock/search behavior is not diagnosed by this audit. | Open limitation |
| F-08 | No official hazard/regulatory data is bundled or authorized for use; sample CSV is synthetic. | No regulatory conclusion is inferred from sample or empty data. Owner must supply licensed authoritative data. | Open limitation |
| F-09 | Evidence lookup results are not linked to reports. | JSON and HTML report limitations explicitly disclose that external research evidence is not included. | Missing feature |
| F-10 | PDF is a browser print/Save-as-PDF path, not a generated API file; browser harness did not capture a readable PDF. | Keep UI wording truthful; API rejects PDF and provides HTML for printing. | Partial / unverified |
| F-11 | No local LLM, identity-by-CAS lookup, database backup/restore, or dedicated sections for all requested workstation areas. | Documented as absent; no mock implementations added. | Missing features |
| F-12 | External provider's live behavior could not be verified because no authorized key/request was available. | Mocked transports cover provider success, errors, caching and local-only behavior; no live query was issued. | Blocked |
| F-13 | Fresh/low-disk/interrupted install, destructive uninstall, database corruption, GPU OOM and full offline isolation were not run. | Avoided host-destructive or resource-risky tests; record as blocked/unverified, not passed. | Open verification |
| F-14 | First browser JSON-export attempt reached the still-running pre-change server and received HTTP 400 (`format must be html or csv`). | Root cause was stale loaded code, not source: restarted only the isolated worker using the same test data, then API returned 200 and browser created the JSON blob link. | Resolved |
| F-15 | Browser harness timed out waiting for a browser-managed download event despite a successful report response. | Verified API 200 and a temporary `screening-report.json` anchor with a `blob:` URL. On-disk download/file contents remain unverified. | Partial / unverified |
| F-16 | Initial desktop entry validation warned that `Science;Education;` declared multiple main categories. | Changed the generated launcher to the single `Science;` category; both installed desktop entries now pass `desktop-file-validate` without warnings. | Fixed |
| F-17 | Reference import trusted only the unchecked-by-default `is_sample` form field; the supplied synthetic fixture could be imported as non-sample evidence if the user missed the checkbox. | Importer now conservatively flags the whole snapshot SAMPLE when it finds explicit fixture text or a reserved `.invalid` source domain, returns a warning, and the UI displays it. Direct import regression verifies every screening match remains `is_sample=true`. | Fixed |
