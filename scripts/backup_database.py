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
    parser.add_argument("--restore", type=Path, metavar="BACKUP",
                        help="copy a backup to a new database file instead of creating a backup")
    parser.add_argument("--output", type=Path,
                        help="Destination file; required with --restore and must not already exist")
    args = parser.parse_args()

    if args.restore:
        if not args.output:
            parser.error("--output is required with --restore; existing files are never replaced")
        source = args.restore.expanduser()
        destination = args.output.expanduser()
        action = "Verified database copy restored to"
    else:
        source = args.source.expanduser()
        if args.output:
            destination = args.output.expanduser()
        else:
            stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%S.%fZ")
            destination = settings.home / "backups" / f"retrosynth-{stamp}.sqlite3"
        action = "Verified SQLite backup created"

    try:
        backup = create_database_backup(source, destination)
    except (OSError, sqlite3.Error, ValueError) as exc:
        parser.error(f"Could not copy database: {exc}")
    print(f"{action}: {backup}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
