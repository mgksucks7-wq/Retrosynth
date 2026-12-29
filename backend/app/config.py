"""Runtime configuration. All user data lives under ~/MolecularAI by default."""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path


def _home() -> Path:
    return Path(os.environ.get("RETROSYNTH_HOME", Path.home() / "MolecularAI")).expanduser()


@dataclass
class Settings:
    home: Path = field(default_factory=_home)
    host: str = "127.0.0.1"  # never bind publicly by default
    port: int = 8765
    # Privacy defaults: nothing leaves the machine unless explicitly enabled.
    local_only: bool = True
    external_search_enabled: bool = False
    search_provider: str = "brave"
    search_min_interval_s: float = 1.1  # Brave free tier is ~1 request/second
    search_cache_ttl_s: int = 7 * 24 * 3600
    stale_after_days: int = 30
    http_timeout_s: float = 10.0

    @property
    def db_path(self) -> Path:
        return self.home / "retrosynth.sqlite3"

    @property
    def snapshots_dir(self) -> Path:
        return self.home / "snapshots"

    @property
    def models_dir(self) -> Path:
        return self.home / "models"

    @property
    def logs_dir(self) -> Path:
        return self.home / "logs"

    @property
    def jobs_dir(self) -> Path:
        return self.home / "jobs"

    @property
    def aizynth_config(self) -> Path:
        return Path(os.environ.get("AIZYNTH_CONFIG", self.models_dir / "aizynthfinder" / "config.yml"))

    @property
    def opsin_jar(self) -> Path:
        default = self.home / "tools" / "opsin" / "opsin-cli-2.10.0-jar-with-dependencies.jar"
        return Path(os.environ.get("OPSIN_JAR", default)).expanduser()

    def ensure_dirs(self) -> None:
        for p in (self.home, self.snapshots_dir, self.models_dir, self.logs_dir, self.jobs_dir):
            p.mkdir(parents=True, exist_ok=True)


def get_settings() -> Settings:
    return Settings()
