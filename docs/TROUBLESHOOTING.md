# Troubleshooting
* **Doctor says "aizynthcli not found"** - re-run `scripts/install.sh`; AiZynthFinder needs Python 3.10-3.12.
* **"config not found"** - run `scripts/download_models.sh`.
* **Retrosynthesis returns 503** - by design: no engine/models means no routes. Fix what doctor lists.
* **A search completes with one target node and no reactions** - compare the job's `expansion` key order with the
  original AiZynthFinder config. The CLI selects the first configured expansion policy when no `--policy` is
  passed; sorting YAML keys can silently change the selected policy. Current job config generation preserves the
  original order (`uspto` before `ringbreaker` for the installed config). Inspect the job log and output; do not
  treat an unsolved tree as a synthesis route.
* **Database migration runs on startup** - existing SQLite databases are backed up first as
  `<name>.pre-migration-<UTC timestamp>.sqlite3` with owner-only permissions. Keep the backup until the upgraded
  database has been checked.
* **Create a manual database backup** - run `./.venv/bin/python scripts/backup_database.py`. By default it writes
  a timestamped, owner-only SQLite backup under `~/MolecularAI/backups/` (or `$RETROSYNTH_HOME/backups/`).
  Use `--output PATH` for a chosen destination; existing files are never overwritten. The command runs SQLite's
  integrity check before reporting success. To copy a backup to a new database file without replacing the live
  database, run `./.venv/bin/python scripts/backup_database.py --restore BACKUP --output NEW_DB`. Existing files
  are never overwritten. In-place restore and recovery testing are not implemented; do not replace the live
  database manually.
* **Search returns 403** - local-only mode or external search is disabled (Settings), or you did not confirm.
* **429 from search** - provider rate limit; wait and retry; cached results are reused.
* **Reference import rejected (422)** - fix the listed rows; imports are all-or-nothing.
* **GPU not used** - the default AiZynthFinder models run on CPU; GPU use is an upstream config matter.
