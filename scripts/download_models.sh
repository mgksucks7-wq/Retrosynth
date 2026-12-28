#!/usr/bin/env bash
# Downloads AiZynthFinder's public models + stock using its OFFICIAL command. Several GB; network needed.
set -euo pipefail
HOME_DIR="${RETROSYNTH_HOME:-$HOME/MolecularAI}"
TARGET="$HOME_DIR/models/aizynthfinder"
mkdir -p "$TARGET"
if [ -f "$TARGET/config.yml" ] && [ "${1:-}" != "--force" ]; then
  echo "Already present at $TARGET (use --force to re-download)."; exit 0
fi
echo "This will download the AiZynthFinder public data from its official source into $TARGET."
read -r -p "Continue? [y/N] " a; [ "$a" = "y" ] || exit 0
micromamba run -n retrosynth download_public_data "$TARGET"
echo "Check the download against upstream's published file list/licenses in docs/LICENSES.md."
