#!/usr/bin/env bash
# Removes the conda env only. Your data in ~/MolecularAI is NOT deleted.
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
HOME_DIR="${RETROSYNTH_HOME:-$HOME/MolecularAI}"
read -r -p "Remove the 'retrosynth' environment? User data in $HOME_DIR is kept. [y/N] " a
[ "$a" = "y" ] || { echo "Cancelled."; exit 0; }
micromamba env remove -y -n retrosynth
python3 "$ROOT/scripts/install_desktop_entry.py" --remove
echo "Environment removed. To delete your data, remove $HOME_DIR yourself."
echo "App files (this folder) were not removed."
