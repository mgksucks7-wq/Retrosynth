---
name: verify-route-display
description: Verify route tree parsing, UI rendering and per-compound screening against a real multi-step route
agent: agent
---

# Task: prove route display and route screening on a real multi-step route

Read `.github/copilot-instructions.md` and `AI_HANDOFF.md`. **Precondition:** a real engine search has returned a tree with at least one
reaction (`number_of_steps` >= 1). If not, stop and tell the owner to run `/diagnose-no-routes` first. Never hand-write a route.

## Steps
1. Run one real search for a benign target that solves (for example ibuprofen) through the app, with small limits. Save the raw
   `output.json.gz` from the job folder.
2. Inspect the real tree shape: node `type` values (`mol`, `reaction`), the `children` structure, `in_stock`, reaction `metadata`, and `scores`.
3. Compare with `retro.parse_output`, the route-screening extractor (backend) and the UI `Tree` component (`frontend/src/App.tsx`).
   Fix any mismatch (missing reaction nodes, children, stock flags, repeated molecules, route indexing).
4. Save a trimmed real tree (a few KB, benign) as `tests/fixtures/`. Write tests that parse it and extract every molecule (target,
   intermediates, precursors) with correct locations (`row`, `route`, `path`).
5. Route screening checks, using the SAMPLE reference data only (label it as sample): one route containing a listed compound, one with a
   conflicting compound, one all-unknown (no reference data), one all-no-match. In every case the overall label comes from
   `screening.compliance_label`, no route is ever labeled compliant, and no-match reads "not clearance".
6. Exercise the UI in a real browser against the running app: loading, progress, cancel, the route tree with reactions, per-compound status and
   filters, project save, report export. Record what you saw, not what you expect.
7. Generate HTML/CSV/JSON reports for the job. Check they include engine version, config/limits, data-version hash, omissions
   (reagents/solvents usually absent) and the disclaimer, and that the route data is present only because a real job produced it.

## Done when
`pytest -q` and `npm run build` are green; the UI shows a real multi-step route; tests cover the real tree shape; `AI_HANDOFF.md`
(Change log + Error log), `docs/STATUS.md` and `reports/TEST_REPORT.md` are updated with machine, versions and date.
Mark anything not browser-tested as untested.

## Final response
What the real tree looked like, what had to change, tests added, what was manually verified versus automated, and open issues.
