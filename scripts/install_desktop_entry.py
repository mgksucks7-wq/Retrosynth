#!/usr/bin/env python3
"""Install or remove the per-user Retrosynth application shortcut."""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

MARKER = "X-Retrosynth-Managed=true"
ROOT = Path(__file__).resolve().parents[1]


def exec_argument(path: Path) -> str:
    escaped = str(path).replace("\\", "\\\\").replace('"', '\\"').replace("$", "\\$").replace("`", "\\`")
    return f'"{escaped}"'


def desktop_content() -> str:
    return "\n".join((
        "[Desktop Entry]",
        "Type=Application",
        "Name=Retrosynth",
        "Comment=Launch the local Retrosynth workstation",
        f"Exec=python3 {exec_argument(ROOT / 'scripts' / 'open_app.py')}",
        "Icon=applications-science",
        "Terminal=true",
        "Categories=Science;",
        "StartupNotify=true",
        MARKER,
        "",
    ))


def write_managed_entry(path: Path, content: str, *, executable: bool) -> None:
    if path.is_symlink():
        raise RuntimeError(f"Refusing to replace symbolic link: {path}")
    if path.exists() and MARKER not in path.read_text(encoding="utf-8"):
        raise RuntimeError(f"Refusing to overwrite an unmanaged desktop file: {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    path.chmod(0o755 if executable else 0o644)


def remove_managed_entry(path: Path) -> bool:
    if path.is_symlink():
        print(f"Keeping symbolic link: {path}")
        return False
    if not path.is_file():
        return False
    if MARKER not in path.read_text(encoding="utf-8"):
        print(f"Keeping unmanaged desktop file: {path}")
        return False
    path.unlink()
    return True


def update_desktop_database(directory: Path) -> None:
    updater = shutil.which("update-desktop-database")
    if updater:
        subprocess.run([updater, str(directory)], check=False, stdout=subprocess.DEVNULL)


def main() -> int:
    home = Path.home()
    data_home = Path(os.environ.get("XDG_DATA_HOME", home / ".local" / "share"))
    application_file = data_home / "applications" / "retrosynth.desktop"
    desktop_dir = Path(os.environ.get("RETROSYNTH_DESKTOP_DIR", home / "Desktop"))
    desktop_file = desktop_dir / "Retrosynth.desktop"
    try:
        if "--remove" in sys.argv[1:]:
            removed_app = remove_managed_entry(application_file)
            removed_desktop = remove_managed_entry(desktop_file)
            update_desktop_database(application_file.parent)
            print("Removed managed Retrosynth shortcut(s)." if removed_app or removed_desktop
                  else "No managed Retrosynth shortcut found.")
            return 0

        content = desktop_content()
        validator = shutil.which("desktop-file-validate")
        if validator:
            import tempfile
            with tempfile.NamedTemporaryFile("w", encoding="utf-8", suffix=".desktop") as candidate:
                candidate.write(content)
                candidate.flush()
                subprocess.run([validator, candidate.name], check=True)
        write_managed_entry(application_file, content, executable=False)
        print(f"Installed app-menu shortcut: {application_file}")
        if desktop_dir.is_dir():
            write_managed_entry(desktop_file, content, executable=True)
            print(f"Installed Desktop icon: {desktop_file}")
        else:
            print(f"No Desktop folder at {desktop_dir}; use the Retrosynth app-menu shortcut.")
        update_desktop_database(application_file.parent)
        return 0
    except (OSError, RuntimeError, subprocess.CalledProcessError) as exc:
        print(f"Desktop shortcut update failed: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
