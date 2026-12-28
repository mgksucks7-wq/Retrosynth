#!/usr/bin/env bash
# Reports what is installed/missing. Exits 1 if anything required is missing.
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
HOME_DIR="${RETROSYNTH_HOME:-$HOME/MolecularAI}"
rc=0
ok(){ echo "[ OK ] $*"; }; bad(){ echo "[MISS] $*"; rc=1; }; warn(){ echo "[WARN] $*"; }
command -v micromamba >/dev/null && ok micromamba || bad "micromamba"
if micromamba env list 2>/dev/null | grep -qE "^\s*retrosynth\s"; then
  ok "env retrosynth"
  micromamba run -n retrosynth python -c "import rdkit,fastapi,sqlalchemy;print('       rdkit',rdkit.__version__)" 2>/dev/null && ok "python deps" || bad "python deps (re-run install.sh)"
  micromamba run -n retrosynth python - <<PY || rc=1
import sys; sys.path.insert(0, "$ROOT")
from backend.app.config import get_settings
from backend.app import retro
d = retro.diagnostics(get_settings())
print("[ OK ] retrosynthesis backend ready" if d.ready else "[MISS] retrosynthesis backend not ready")
for m in d.messages: print("       " + m)
PY
else bad "env retrosynth"; fi
[ -d "$ROOT/frontend/dist" ] && ok "frontend built" || warn "frontend not built (API-only)"
[ -d "$HOME_DIR" ] && ok "data dir $HOME_DIR" || bad "data dir $HOME_DIR"
command -v nvidia-smi >/dev/null && nvidia-smi --query-gpu=name,driver_version --format=csv,noheader || warn "no NVIDIA GPU detected"
exit $rc
