from __future__ import annotations

import logging
import shutil
from datetime import datetime
from pathlib import Path

from .config import settings
from .manifest import (
    ManifestEntry,
    already_ingested,
    load_manifest,
    new_entry,
    save_manifest,
    sha256_of,
)

log = logging.getLogger(__name__)
ACCEPTED_SUFFIXES = {".csv", ".xlsx"}


def _today_partition() -> Path:
    today = datetime.now(tz=settings.tz).strftime("%Y-%m-%d")
    return settings.raw_dir / today


def _atomic_copy(src: Path, dst: Path) -> None:
    dst.parent.mkdir(parents=True, exist_ok=True)
    tmp = dst.with_suffix(dst.suffix + ".tmp")
    shutil.copy2(src, tmp)
    tmp.replace(dst)


def _resolve_dest_name(
    src: Path, digest: str, partition: Path, manifest: list[ManifestEntry]
) -> str | None:
    if already_ingested(manifest, digest):
        return None

    candidate = partition / src.name
    if not candidate.exists():
        return src.name

    suffix = src.suffix
    stem = src.stem
    return f"{stem}__{digest[:8]}{suffix}"


def ingest_files() -> int:
    if not settings.landing_dir.is_dir():
        log.error("No existe la carpeta de landing: %s", settings.landing_dir)
        return 0

    partition = _today_partition()
    partition.mkdir(parents=True, exist_ok=True)
    manifest = load_manifest(partition)

    sources = sorted(
        p for p in settings.landing_dir.iterdir()
        if p.is_file() and p.suffix.lower() in ACCEPTED_SUFFIXES
    )
    if not sources:
        log.warning("No hay ficheros validos en %s", settings.landing_dir)
        return 0

    log.info("Ingestando %d ficheros -> %s", len(sources), partition)
    copied = 0
    for src in sources:
        try:
            digest = sha256_of(src)
            dest_name = _resolve_dest_name(src, digest, partition, manifest)
            if dest_name is None:
                log.info("  %s ya ingestado (sha256=%s). Omitido.",
                         src.name, digest[:8])
                continue

            dest = partition / dest_name
            _atomic_copy(src, dest)
            entry = new_entry(src, dest_name, digest)
            manifest.append(entry)
            copied += 1
            log.info("  %s -> %s (sha256=%s, %d bytes)",
                     src.name, dest_name, digest[:8], entry.size_bytes)
        except OSError as e:
            log.error("Fallo ingestando %s: %s", src.name, e)
            if settings.strict:
                raise

    save_manifest(partition, manifest)
    log.info("Ingesta completada: %d fichero(s) nuevo(s).", copied)
    return copied
