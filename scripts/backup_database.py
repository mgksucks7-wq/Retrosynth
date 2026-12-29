#!/usr/bin/env python3
"""Create a private, integrity-checked SQLite backup without overwriting files."""
from __future__ import annotations

import argparse
import datetime as dt
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from backend.app.config import get_settings
from backend.app.db import create_database_backup


def main() -> int:
    settings = get_settings()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=settings.db_path,
                        help=f"SQLite database to back up (default: {settings.db_path})")
    parser.add_argument("--output", type=Path,
                        help="Backup destination; must not already exist")
    args = parser.parse_args()

    source = args.source.expanduser()
    if args.output:
        destination = args.output.expanduser()
    else:
        stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%S.%fZ")
        destination = settings.home / "backups" / f"retrosynth-{stamp}.sqlite3"

    try:
        backup = create_database_backup(source, destination)
    except (OSError, sqlite3.Error, ValueError) as exc:
        parser.error(f"Could not create database backup: {exc}")
    print(f"Verified SQLite backup created: {backup}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
