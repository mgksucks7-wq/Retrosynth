#!/usr/bin/env bash
# Write exact installed versions to requirements.lock without Conda build paths.
set -euo pipefail
cd "$(dirname "$0")/.."
pip list --format=freeze > requirements.lock
echo "Wrote requirements.lock ($(wc -l < requirements.lock) packages)"
