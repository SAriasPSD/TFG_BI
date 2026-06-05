from __future__ import annotations

import hashlib
import json
import logging
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path

from .config import settings

log = logging.getLogger(__name__)
MANIFEST_NAME = "_manifest.json"
_CHUNK = 1024 * 1024


@dataclass(frozen=True)
class ManifestEntry:
    source_name: str
    dest_name: str
    sha256: str
    size_bytes: int
    ingested_at: str


def sha256_of(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(_CHUNK), b""):
            h.update(chunk)
    return h.hexdigest()


def _manifest_path(folder: Path) -> Path:
    return folder / MANIFEST_NAME


def load_manifest(folder: Path) -> list[ManifestEntry]:
    path = _manifest_path(folder)
    if not path.is_file():
        return []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        log.warning("Manifest corrupto en %s (%s). Se regenerara.", path, e)
        return []
    return [ManifestEntry(**row) for row in data]


def save_manifest(folder: Path, entries: list[ManifestEntry]) -> None:
    path = _manifest_path(folder)
    tmp = path.with_suffix(path.suffix + ".tmp")
    payload = json.dumps(
        [asdict(e) for e in entries], indent=2, ensure_ascii=False
    )
    tmp.write_text(payload, encoding="utf-8")
    tmp.replace(path)


def already_ingested(entries: list[ManifestEntry], digest: str) -> bool:
    return any(e.sha256 == digest for e in entries)


def new_entry(source: Path, dest_name: str, digest: str) -> ManifestEntry:
    return ManifestEntry(
        source_name=source.name,
        dest_name=dest_name,
        sha256=digest,
        size_bytes=source.stat().st_size,
        ingested_at=datetime.now(tz=settings.tz).isoformat(timespec="seconds"),
    )
