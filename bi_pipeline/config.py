from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT: Path = Path(__file__).resolve().parent.parent


def _load_dotenv(path: Path) -> None:
    if not path.is_file():
        return
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        os.environ.setdefault(key, value)


_load_dotenv(ROOT / ".env")


def _path(env_key: str, default: str) -> Path:
    value = os.getenv(env_key, default)
    p = Path(value)
    return p if p.is_absolute() else (ROOT / p).resolve()


def _int(env_key: str, default: int) -> int:
    try:
        return int(os.getenv(env_key, str(default)))
    except ValueError:
        return default


def _bool(env_key: str, default: bool) -> bool:
    raw = os.getenv(env_key, "1" if default else "0").strip().lower()
    return raw in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class Settings:
    root: Path
    db_path: Path
    landing_dir: Path
    raw_dir: Path
    log_dir: Path
    log_level: str
    batch_size: int
    strict: bool
    tz: ZoneInfo


def load_settings() -> Settings:
    tz_name = os.getenv("BI_TZ", "UTC")
    try:
        tz = ZoneInfo(tz_name)
    except Exception:
        tz = ZoneInfo("UTC")

    return Settings(
        root=ROOT,
        db_path=_path("BI_DB_PATH", "bi_database.db"),
        landing_dir=_path("BI_LANDING_DIR", "data"),
        raw_dir=_path("BI_RAW_DIR", "raw_data"),
        log_dir=_path("BI_LOG_DIR", "logs"),
        log_level=os.getenv("BI_LOG_LEVEL", "INFO").upper(),
        batch_size=_int("BI_BATCH_SIZE", 5000),
        strict=_bool("BI_STRICT", True),
        tz=tz,
    )


settings: Settings = load_settings()
