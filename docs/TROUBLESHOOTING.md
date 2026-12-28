# Troubleshooting
* **Doctor says "aizynthcli not found"** - re-run `scripts/install.sh`; AiZynthFinder needs Python 3.10-3.12.
* **"config not found"** - run `scripts/download_models.sh`.
* **Retrosynthesis returns 503** - by design: no engine/models means no routes. Fix what doctor lists.
* **Search returns 403** - local-only mode or external search is disabled (Settings), or you did not confirm.
* **429 from search** - provider rate limit; wait and retry; cached results are reused.
* **Reference import rejected (422)** - fix the listed rows; imports are all-or-nothing.
* **GPU not used** - the default AiZynthFinder models run on CPU; GPU use is an upstream config matter.
