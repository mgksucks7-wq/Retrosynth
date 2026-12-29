#!/usr/bin/env bash
# Retrosynth installer for Pop!_OS / Ubuntu 24.04 (x86_64). Idempotent. Does not touch GPU drivers.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
HOME_DIR="${RETROSYNTH_HOME:-$HOME/MolecularAI}"
ENV_NAME="retrosynth"
say() { printf '\n== %s\n' "$*"; }

say "Checking platform"
[ "$(uname -m)" = "x86_64" ] || { echo "x86_64 required (found $(uname -m))"; exit 1; }
if [ -r /etc/os-release ]; then . /etc/os-release; fi
case "${ID:-}" in
  pop|ubuntu) echo "Detected ${PRETTY_NAME:-$ID}";;
  *) echo "WARNING: untested distribution '${ID:-unknown}'. Continuing; expect to fix things manually.";;
esac
case "${VERSION_ID:-}" in 22.04|24.04) ;; *) echo "WARNING: only Ubuntu/Pop!_OS 24.04 is targeted (found ${VERSION_ID:-?}).";; esac

say "NVIDIA GPU (report only; drivers are never changed)"
if command -v nvidia-smi >/dev/null; then
  nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv,noheader || true
  nvidia-smi | grep -i "CUDA Version" || true
else
  echo "nvidia-smi not found. The app still works on CPU; AiZynthFinder's default models run on CPU."
fi

say "Micromamba"
if ! command -v micromamba >/dev/null; then
  echo "micromamba not found. Install it from https://mamba.readthedocs.io/en/latest/installation/micromamba-installation.html"
  echo "then re-run this script. (Not auto-installed: piping remote scripts to a shell is avoided.)"
  exit 1
fi

say "Creating/updating environment '$ENV_NAME' (python 3.12)"
if micromamba env list | grep -qE "^\s*$ENV_NAME\s"; then
  micromamba install -y -n "$ENV_NAME" -c conda-forge "python=3.12" pip
else
  micromamba create -y -n "$ENV_NAME" -c conda-forge "python=3.12" pip
fi
LOCK="$ROOT/requirements.lock"; REQ="$ROOT/requirements.txt"; [ -f "$LOCK" ] && REQ="$LOCK"
micromamba run -n "$ENV_NAME" python -m pip install -r "$REQ"

say "Creating data directories in $HOME_DIR (existing data is never overwritten)"
mkdir -p "$HOME_DIR"/{models,snapshots,logs,jobs}

say "Offline chemical-name conversion (optional)"
if command -v java >/dev/null; then
  "$ROOT/scripts/install_opsin.sh"
else
  echo "Java not found: plain chemical-name conversion is unavailable. SMILES input still works."
fi

say "Frontend (optional; needs Node 20+)"
if command -v npm >/dev/null && [ -d "$ROOT/frontend" ]; then
  (cd "$ROOT/frontend" && npm ci 2>/dev/null || npm install) && (cd "$ROOT/frontend" && npm run build)
else
  echo "npm not found: the JSON API still works at /docs, but the web UI is not built."
fi

say "Done. Models are NOT downloaded yet. Run: scripts/download_models.sh"
echo "Then: scripts/doctor.sh   and   scripts/launch.sh"

say "Desktop application shortcut"
python3 "$ROOT/scripts/install_desktop_entry.py"
