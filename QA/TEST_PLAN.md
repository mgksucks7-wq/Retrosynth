# Full-audit test plan

## Purpose and scope

This plan maps to the user's audit specification in `REQUIREMENTS_TRACEABILITY.md`. It covers host/runtime,
chemistry inputs, the real retrosynthesis engine, screening/data provenance, optional web research, GUI, persistence,
reports, offline/GPU behavior, privacy, installation and the benign end-to-end workflow.

## Safety and data boundaries

- Use benign targets (ethanol, aspirin, benzene, acetic acid, alanine) and the repository's explicitly fabricated,
  non-regulatory CSV, imported only into `/tmp/retrosynth-qa-audit.piTqI4`.
- Do not search for controlled-substance routes, upload real data, send external queries without key/authorization,
  download large model files, change CUDA/driver settings, or run destructive uninstall.
- Keep all app access on 127.0.0.1. Do not copy launch tokens into reports.
- Preserve the user-provided attachment as read-only and preserve the pre-existing untracked `y/` directory.

## Baseline and final automated commands

| Purpose | Command / evidence |
|---|---|
| Backend baseline and final regression | `./.venv/bin/pytest -q` |
| Real-engine integration | `AIZYNTH_CONFIG=/home/johnapple/MolecularAI/models/aizynthfinder/config.yml micromamba run -n retrosynth .venv/bin/pytest -q -m integration tests/test_retro_integration.py -k real_search_and_cancel` |
| Frontend type-check and production bundle | `micromamba run -p /tmp/retrosynth-node20 npm run build --prefix frontend` |
| Dependency integrity | `./.venv/bin/pip check`; engine environment `pip check` recorded in the baseline |
| Installer diagnostics | Read-only `scripts/doctor.sh`; do not run uninstall or modify host driver/CUDA |

## Focused test procedures

1. **Host/environment:** record OS/kernel, Python versions, CPU/RAM/disk, GPU/VRAM/driver, ONNX providers, package
   integrity and loopback bind.
2. **Molecule input:** unit/API tests for benign valid structures, malformed/empty input, canonical identifiers,
   formula/weight, charged/multicomponent structure, and local name conversion. In the isolated UI, exercise
   stereochemistry, mixture warning and malformed entry. Test SDF/MOL parser and upload edge cases where available.
3. **Engine:** run actual local AiZynthFinder integrations with benign inputs; inspect status/config/output; verify
   user-stock selection and process-group cancellation; never treat an unsolved tree as a route.
4. **Screening/import:** import only the labeled synthetic fixture; test exact/name/CAS/source matching, conflicts,
   unknown/no-match, invalid CAS, malformed JSON/URL/InChIKey, duplicates, snapshot checksum and rollback.
5. **GUI:** navigate all existing tabs; test project create/save/reopen, real search, running-state cancellation,
   screening, report actions and local-only evidence preview. Record absent sections rather than inventing UI.
6. **Reports:** API tests for escaped HTML, parseable CSV, JSON schemas, route data, engine metadata, screening
   source provenance, dataset label/hash, disclaimers, limitations and unsupported PDF/API behavior. In browser,
   verify a JSON response is 200 and generates a blob download link.
7. **Privacy/research:** use mocked transport for provider success/error/cache paths. Verify local-only mode issues
   no request. Do not issue a real external query without an authorized key.
8. **Database/install/offline/GPU:** cover migrations, project lifecycle, audit, import rollback, real local engine,
   and doctor. Do not run destructive uninstall, clean-room installation, host network isolation, GPU OOM, or
   system-level driver operations.

## Acceptance rules

- PASS requires executed test evidence, not source presence or a button.
- Distinguish MISSING from BLOCKED and UNVERIFIED; do not treat unavailable official data as negative evidence.
- Any unresolved/unknown/conflicting screen remains non-clearance; sample records remain labeled synthetic.
- Final readiness cannot be RELEASE READY while core route usefulness, official source data, report/PDF capture,
  live database recovery or required end-to-end items remain unverified or incomplete.
