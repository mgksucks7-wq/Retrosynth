#!/usr/bin/env bash
# Write exact installed versions to requirements.lock (run after a verified install).
set -euo pipefail
cd "$(dirname "$0")/.."
pip freeze --exclude-editable > requirements.lock
echo "Wrote requirements.lock ($(wc -l < requirements.lock) packages)"
