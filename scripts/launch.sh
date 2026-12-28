#!/usr/bin/env bash
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
echo "Retrosynth on http://127.0.0.1:${PORT:-8765}  (loopback only)"
exec micromamba run -n retrosynth python -m uvicorn backend.app.main:create_app --factory \
  --host 127.0.0.1 --port "${PORT:-8765}"
