# Local Retrosynth paths

Machine-specific inventory checked on 2026-12-29. Paths may differ on another installation.
The application data root defaults to `~/MolecularAI`; `RETROSYNTH_HOME` can override it.

## Project checkout

- Repository: `/home/johnapple/retroisythn/retrosynth`
- Python virtual environment: `.venv/`
- Frontend dependencies: `frontend/node_modules/`
- Generated frontend build: `frontend/dist/` (local build output; not committed)
- Source, tests, and reports are in the repository; see `backend/`, `frontend/src/`,
  `tests/`, `docs/`, `reports/`, and `QA/`.
- Captured real AiZynthFinder route fixture:
  `tests/fixtures/aizynth_4_4_1_ibuprofen_solved.json`
- Untracked items intentionally left untouched during this work: `y/` and `aizynthcli1.log`.

## Application data and engine

- Data root: `/home/johnapple/MolecularAI`
- Production SQLite database: `/home/johnapple/MolecularAI/retrosynth.sqlite3`
- Pre-migration database backup:
  `/home/johnapple/MolecularAI/retrosynth.pre-migration-20261229T224556.756052Z.sqlite3`
- Job files: `/home/johnapple/MolecularAI/jobs/`
- Default snapshot directory: `/home/johnapple/MolecularAI/snapshots/`
- Default application log directory: `/home/johnapple/MolecularAI/logs/`
- Default manual backup directory: `/home/johnapple/MolecularAI/backups/`
- AiZynthFinder model, stock, and configuration directory:
  `/home/johnapple/MolecularAI/models/aizynthfinder/`
- Default AiZynthFinder configuration:
  `/home/johnapple/MolecularAI/models/aizynthfinder/config.yml`
- Default local OPSIN JAR:
  `/home/johnapple/MolecularAI/tools/opsin/opsin-cli-2.10.0-jar-with-dependencies.jar`
- Micromamba executable: `/home/johnapple/.local/bin/micromamba`
- AiZynthFinder environment: `/home/johnapple/micromamba/envs/retrosynth`
- Frontend Node 20 environment: `/tmp/retrosynth-node20`

Model and stock files remain outside Git and are not included in release archives.
Their separate license terms have not been verified.

## QA outputs and launchers

- Real engine output captured for route-parser/UI verification:
  `/tmp/retrosynth-real-app-86xwbis_/home/jobs/3/output.json.gz`
- QA audit test data was isolated under `/tmp/retrosynth-qa-audit.piTqI4`.
  Temporary directories may be removed by system cleanup.
- Per-user application-menu shortcut:
  `/home/johnapple/.local/share/applications/retrosynth.desktop`
- Desktop shortcut: `/home/johnapple/Desktop/Retrosynth.desktop`
- Browser QA pages used local addresses `http://127.0.0.1:18765/`,
  `http://127.0.0.1:18766/`, and `http://127.0.0.1:18767/`.
  These addresses are only available while their local server processes are running.

## Release status

The source archive is available at `/home/johnapple/retroisythn/retrosynth-0.2.0.zip`.
It is generated from committed `HEAD`; no model files, databases, secrets, or `frontend/dist/`
output should be added to Git or a release ZIP.
