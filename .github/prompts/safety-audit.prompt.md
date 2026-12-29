---
name: safety-audit
description: Read-mostly audit that the screening, privacy and no-fabrication rules still hold; reports findings and adds missing tests
agent: agent
---

# Task: audit the rules in `.github/copilot-instructions.md` against the code

Run this after any large change. It is an audit: report findings first; change code only to add tests or to fix a confirmed violation.
Back every finding with a file and line, a test name, or command output. Say "could not verify" when you could not.

## Checks
1. **No evasion logic.** Search `backend/` and `frontend/src` for anything that ranks, filters, substitutes or steers routes/precursors using
   regulatory or screening results, or that suggests alternatives to avoid a flagged compound. Search must stay independent of screening.
   Confirm user-supplied "available chemicals" lists only define stock; they are never filtered by, or generated from, screening results.
2. **Labels.** Every place that produces an overall/compliance label goes through `screening.compliance_label`. Grep UI, reports (HTML/CSV/JSON) and API
   text for "compliant", "safe", "legal", "unregulated", "approved", "cleared". Each must be negated, quoted from the disclaimer, or absent.
   No-match text always includes "not clearance". Confirm there is a test for each case (listed, possible, conflicting, unknown, no-match, reviewed).
3. **Fabrication.** Confirm engine-missing paths return 503 and no code path creates route data except from real job output. Confirm sample data is
   only in `data/templates/` and always carries the sample flag in reports.
4. **Privacy.** With local-only mode ON, run the test that proves no outbound request (mock transport that fails on any call), and also check
   OPSIN conversion and report generation make none. Confirm external search is off by default, requires preview and confirmation, and sends only
   the query text. Confirm no telemetry or auto-update code exists.
5. **Local API.** Binds 127.0.0.1; Host/Origin checks; per-launch token required on API routes; token not logged or persisted; key never returned or audited.
6. **Subprocess and files.** All subprocess calls use argument arrays; user paths and uploads are validated; uploads are size-limited; report HTML is escaped.
7. **Secrets.** Scan the working tree and `git log -p` for keys/tokens; confirm `.gitignore` covers `.env`, databases, models and `frontend/dist`.
8. **Docs honesty.** Compare `docs/STATUS.md` and `reports/TEST_REPORT.md` claims with what tests and logs actually show; list overclaims.

## Output
Write `reports/SAFETY_AUDIT.md` (date, commit, per-check result: pass / fail / could not verify, with evidence), add tests for any gap, fix confirmed
violations in small commits, and add a Change log row to `AI_HANDOFF.md`. If a rule would have to be weakened to pass, stop and tell the owner instead.
