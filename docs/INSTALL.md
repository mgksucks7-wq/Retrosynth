# Install (Pop!_OS / Ubuntu 24.04, x86_64)
1. Install micromamba: https://mamba.readthedocs.io/en/latest/installation/micromamba-installation.html
2. `scripts/install.sh` - creates env `retrosynth` (Python 3.12; AiZynthFinder needs 3.10-3.12),
   installs `requirements.txt` (or `requirements.lock` if you generated one with `scripts/freeze.sh`),
   builds the UI if Node 20+ is present. GPU drivers are only reported, never changed.
3. `scripts/download_models.sh` - runs upstream's `download_public_data` into `~/MolecularAI/models/aizynthfinder`
   (several GB). Read the upstream data terms first (docs/LICENSES.md).
4. `scripts/doctor.sh` - lists anything missing. `scripts/launch.sh` - serves on 127.0.0.1:8765.
The installer, public model download, and `doctor.sh` were run on Pop!_OS 24.04. A real aspirin search completed
but returned an unsolved target-only tree; this is not evidence that the planner can produce a useful disconnection.
The UI, `launch.sh`, and `uninstall.sh` still need end-to-end verification on the target machine.
