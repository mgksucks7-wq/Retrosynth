import json
import os
import subprocess
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from scripts import open_app

ROOT = Path(__file__).resolve().parents[1]
INSTALLER = ROOT / "scripts" / "install_desktop_entry.py"


def test_desktop_shortcut_install_and_remove(tmp_path):
    home = tmp_path / "home"
    desktop = home / "Desktop"
    desktop.mkdir(parents=True)
    env = {
        **os.environ,
        "HOME": str(home),
        "XDG_DATA_HOME": str(home / ".local" / "share"),
        "RETROSYNTH_DESKTOP_DIR": str(desktop),
    }

    installed = subprocess.run([sys.executable, str(INSTALLER)], env=env, capture_output=True, text=True)
    app_entry = home / ".local" / "share" / "applications" / "retrosynth.desktop"
    desktop_entry = desktop / "Retrosynth.desktop"

    assert installed.returncode == 0, installed.stderr
    assert "Name=Retrosynth" in app_entry.read_text()
    assert f"Exec=python3 \"{ROOT}/scripts/open_app.py\"" in app_entry.read_text()
    assert desktop_entry.is_file() and os.access(desktop_entry, os.X_OK)

    removed = subprocess.run([sys.executable, str(INSTALLER), "--remove"], env=env, capture_output=True, text=True)
    assert removed.returncode == 0, removed.stderr
    assert not app_entry.exists() and not desktop_entry.exists()


def test_desktop_installer_preserves_unmanaged_shortcut(tmp_path):
    home = tmp_path / "home"
    applications = home / ".local" / "share" / "applications"
    applications.mkdir(parents=True)
    shortcut = applications / "retrosynth.desktop"
    shortcut.write_text("Name=User custom shortcut\n")
    env = {**os.environ, "HOME": str(home), "XDG_DATA_HOME": str(home / ".local" / "share")}

    result = subprocess.run([sys.executable, str(INSTALLER)], env=env, capture_output=True, text=True)

    assert result.returncode == 1
    assert "Refusing to overwrite" in result.stderr
    assert shortcut.read_text() == "Name=User custom shortcut\n"


def test_launcher_recognizes_authenticated_retrosynth_server():
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path == "/api/session":
                status, body = 200, {"token": "test-token"}
            elif self.path == "/api/status" and self.headers.get("Authorization") == "Bearer test-token":
                status, body = 200, {
                    "version": "0.1.0", "local_only": True, "retrosynthesis": {},
                }
            else:
                status, body = 401, {"detail": "unauthorized"}
            encoded = json.dumps(body).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(encoded)))
            self.end_headers()
            self.wfile.write(encoded)

        def log_message(self, _format, *_args):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        assert open_app.is_retrosynth_running(server.server_port)
    finally:
        server.shutdown()
        thread.join(timeout=2)
        server.server_close()


def test_launcher_reuses_running_instance_before_selecting_free_port(monkeypatch):
    monkeypatch.setattr(open_app, "is_retrosynth_running", lambda port: port == 8766)
    monkeypatch.setattr(open_app, "port_is_free", lambda _port: True)

    assert open_app.choose_port(8765) == (8766, True)


def test_launcher_starts_server_and_opens_browser(monkeypatch):
    class Process:
        pid = 1234

        def poll(self):
            return None

        def wait(self):
            return 0

    launched = {}
    opened = []
    process = Process()
    monkeypatch.setattr(open_app, "choose_port", lambda _port: (8767, False))
    monkeypatch.setattr(open_app, "find_micromamba", lambda: Path("/home/test/.local/bin/micromamba"))
    monkeypatch.setattr(open_app, "is_retrosynth_running", lambda _port: True)
    monkeypatch.setattr(
        open_app.subprocess, "Popen",
        lambda *args, **kwargs: launched.update(args=args, kwargs=kwargs) or process,
    )
    monkeypatch.setattr(open_app.webbrowser, "open_new_tab", lambda url: opened.append(url) or True)
    monkeypatch.setattr(open_app, "stop_process_group", lambda _process: None)
    monkeypatch.setenv("PORT", "8765")

    assert open_app.main() == 0
    assert opened == ["http://127.0.0.1:8767"]
    assert launched["kwargs"]["env"]["PORT"] == "8767"
    assert launched["kwargs"]["start_new_session"] is True


def test_launcher_reuses_running_service_without_starting_another(monkeypatch):
    opened = []

    def unexpected_start(*_args, **_kwargs):
        raise AssertionError("an existing Retrosynth instance should be reused")

    monkeypatch.setattr(open_app, "choose_port", lambda _port: (8766, True))
    monkeypatch.setattr(open_app.webbrowser, "open_new_tab", lambda url: opened.append(url) or True)
    monkeypatch.setattr(open_app.subprocess, "Popen", unexpected_start)

    assert open_app.main() == 0
    assert opened == ["http://127.0.0.1:8766"]
