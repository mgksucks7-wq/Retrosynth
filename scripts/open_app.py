#!/usr/bin/env python3
"""Start Retrosynth locally and open its browser UI."""
from __future__ import annotations

import json
import os
import shutil
import signal
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
import webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PORT_SCAN_SIZE = 32


def is_retrosynth_running(port: int, timeout: float = 0.4) -> bool:
    base_url = f"http://127.0.0.1:{port}"
    try:
        with urllib.request.urlopen(f"{base_url}/api/session", timeout=timeout) as response:
            session = json.load(response)
        token = session.get("token")
        if not isinstance(token, str) or not token:
            return False
        request = urllib.request.Request(
            f"{base_url}/api/status", headers={"Authorization": f"Bearer {token}"}
        )
        with urllib.request.urlopen(request, timeout=timeout) as response:
            status = json.load(response)
        return (
            isinstance(status.get("version"), str)
            and isinstance(status.get("retrosynthesis"), dict)
            and isinstance(status.get("local_only"), bool)
        )
    except (OSError, ValueError, urllib.error.URLError):
        return False


def port_is_free(port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as listener:
        try:
            listener.bind(("127.0.0.1", port))
        except OSError:
            return False
    return True


def choose_port(preferred: int) -> tuple[int, bool]:
    ports = range(preferred, min(preferred + PORT_SCAN_SIZE, 65536))
    for port in ports:
        if is_retrosynth_running(port):
            return port, True
    for port in ports:
        if port_is_free(port):
            return port, False
    raise RuntimeError(f"No free local port found in {preferred}-{preferred + PORT_SCAN_SIZE - 1}.")


def find_micromamba() -> Path:
    found = shutil.which("micromamba")
    if found:
        return Path(found)
    for candidate in (
        Path.home() / ".local/bin/micromamba",
        Path.home() / "micromamba/bin/micromamba",
    ):
        if candidate.is_file() and os.access(candidate, os.X_OK):
            return candidate
    raise RuntimeError("micromamba was not found. Run scripts/install.sh from a terminal first.")


def stop_process_group(process: subprocess.Popen) -> None:
    if process.poll() is not None:
        return
    try:
        os.killpg(process.pid, signal.SIGTERM)
        process.wait(timeout=5)
    except (ProcessLookupError, subprocess.TimeoutExpired):
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        process.wait()


def main() -> int:
    try:
        preferred = int(os.environ.get("PORT", "8765"))
        if not 1 <= preferred <= 65535:
            raise ValueError
    except ValueError:
        print("PORT must be a number between 1 and 65535.", file=sys.stderr)
        return 2

    try:
        port, already_running = choose_port(preferred)
        url = f"http://127.0.0.1:{port}"
        if already_running:
            print(f"Retrosynth is already running at {url}.")
            if not webbrowser.open_new_tab(url):
                print(f"Open {url} in your browser.")
            return 0

        micromamba = find_micromamba()
        env = os.environ.copy()
        env["PORT"] = str(port)
        env["PATH"] = f"{micromamba.parent}{os.pathsep}{env.get('PATH', '')}"
        process = subprocess.Popen(
            ["bash", str(ROOT / "scripts" / "launch.sh")],
            cwd=ROOT,
            env=env,
            start_new_session=True,
        )
        try:
            for _ in range(120):
                if process.poll() is not None:
                    return process.returncode or 1
                if is_retrosynth_running(port):
                    break
                time.sleep(0.5)
            else:
                raise RuntimeError("Retrosynth did not become ready within 60 seconds.")

            print(f"Retrosynth is ready at {url}. Press Ctrl+C here to stop it.")
            if not webbrowser.open_new_tab(url):
                print(f"Open {url} in your browser.")
            return process.wait()
        except KeyboardInterrupt:
            print("\nStopping Retrosynth.")
            return 0
        finally:
            stop_process_group(process)
    except (OSError, RuntimeError) as exc:
        print(f"Could not open Retrosynth: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
