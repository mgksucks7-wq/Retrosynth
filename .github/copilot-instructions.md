# Retrosynth: standing instructions for Copilot

Local-first molecular research workstation: FastAPI + SQLite (SQLAlchemy) + RDKit + AiZynthFinder, React/TypeScript UI.
Target: Pop!_OS / Ubuntu 24.04 x86_64, Python 3.12 in a micromamba env named `retrosynth`. Owner: `mgksucks7-wq`. Private repo.

## Read first
`AI_HANDOFF.md` (rules, state, error log) and `docs/STATUS.md`. To do the full build, run the `/build-retrosynth` prompt.

## Rules that must never be weakened (only the owner can change them, in writing)
- The tool **screens and flags**. Never add precursor substitution, route ranking, or search objectives meant to avoid
  DEA or other chemical controls.
- "No exact match" always reads **not clearance**. Never say safe / legal / unregulated / approved because nothing matched.
  Listed, possible, conflicting, unknown or unreviewed items block any "compliant" label. The only decision point is
  `screening.compliance_label`; any change near it needs a test.
- Never ship invented regulatory data (only the labeled SAMPLE rows in `data/templates/`).
- Never fabricate routes or mock success in production code. Missing engine/models means HTTP 503.
- Privacy: local-only ON and external search OFF by default, no telemetry, bind 127.0.0.1, confirm before any external query,
  never send project files or molecule lists to a third party.
- Use only these benign molecules in tests and demos: aspirin `CC(=O)Oc1ccccc1C(=O)O`,
  ibuprofen `CC(C)Cc1ccc(cc1)C(C)C(=O)O`, paracetamol `CC(=O)Nc1ccc(O)cc1`, and ethanol `CCO`.

## Conventions
- Subprocesses use argument arrays, never shell strings. Validate paths and inputs. Pydantic schemas on every API route.
- Never commit secrets, `.env`, `*.sqlite3`, model files, `frontend/dist`. Never force-push.
- Run `pytest -q` (backend) and `cd frontend && npm run build` (UI) before each commit. Add tests with every behavior change.
- Update `AI_HANDOFF.md` in the same commit: a Change log row for changes, an Error log row (exact error text, cause, fixed/open)
  for every failure. Also keep `docs/STATUS.md` and `reports/TEST_REPORT.md` truthful. Mark anything you did not run yourself as UNVERIFIED.
- Be honest in status text: separate implemented / tested / untested / unavailable. Do not claim "fully functional" without passing acceptance tests.
- Ask the owner before: multi-GB downloads, accepting data licenses, deleting user data, anything that sends data off the machine.
- If `git push` is refused (403), stop and report `gh auth status` output. Do not change remotes or credentials.
