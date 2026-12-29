# Install (Pop!_OS / Ubuntu 24.04, x86_64)
1. Install micromamba: https://mamba.readthedocs.io/en/latest/installation/micromamba-installation.html
2. `scripts/install.sh` - creates env `retrosynth` (Python 3.12; AiZynthFinder needs 3.10-3.12),
   installs `requirements.txt` (or `requirements.lock` if you generated one with `scripts/freeze.sh`),
   builds the UI if Node 20+ is present. GPU drivers are only reported, never changed.
3. `scripts/download_models.sh` - runs upstream's `download_public_data` into `~/MolecularAI/models/aizynthfinder`.
   It downloads model and stock assets; size varies by upstream release. Read the upstream data terms first
   (docs/LICENSES.md).
4. `scripts/doctor.sh` - lists anything missing. `scripts/launch.sh` - serves on 127.0.0.1:8765.
   The installer also adds a per-user **Retrosynth** app-menu entry and a clickable `~/Desktop` icon when that
   folder exists. Clicking it starts the local server and opens the browser; the terminal window shows logs and
   `Ctrl+C` stops the server. If the shortcut is not present, run `python3 scripts/install_desktop_entry.py`.
The installer, public model download, and `doctor.sh` were run on Pop!_OS 24.04. A real aspirin search completed
but returned an unsolved target-only tree; this is not evidence that the planner can produce a useful disconnection.
The browser UI has been manually exercised against the local API and engine, and `launch.sh` was verified serving
the app on Pop!_OS. The safe cancellation path of `uninstall.sh` was tested; its environment-removal confirmation
was intentionally not executed. The script keeps user data and app files.

## Local chemical-name conversion
When Java 8+ is available, `scripts/install.sh` installs OPSIN 2.10.0 for offline name-to-SMILES conversion.
To install it separately, run `scripts/install_opsin.sh`; the jar is checksum-verified and stored under
`~/MolecularAI/tools/opsin` (or `$RETROSYNTH_HOME/tools/opsin`). The UI's “Convert name to SMILES locally” action
does not contact the internet. OPSIN handles supported systematic/IUPAC nomenclature and some retained names; the
app also maps the common name “aspirin” locally. Retrosynthesis automatically tries this local conversion when a
target is not valid SMILES, so supported names such as ethanol can be entered directly; the explicit conversion
button remains available. It does not recognize every common name, and unsupported names return a clear error rather
than being guessed or sent online.
OPSIN is MIT licensed; see `docs/LICENSES.md`.
