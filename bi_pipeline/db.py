from __future__ import annotations

import logging
import sqlite3
from contextlib import contextmanager
from typing import Iterator

from .config import settings

log = logging.getLogger(__name__)


def _apply_pragmas(conn: sqlite3.Connection) -> None:
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA synchronous=NORMAL")
    conn.execute("PRAGMA foreign_keys=ON")
    conn.execute("PRAGMA busy_timeout=30000")
    conn.execute("PRAGMA temp_store=MEMORY")
    conn.execute("PRAGMA cache_size=-20000")


@contextmanager
def connect(read_only: bool = False) -> Iterator[sqlite3.Connection]:
    settings.db_path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(
        settings.db_path,
        timeout=30.0,
        isolation_level=None,
        check_same_thread=False,
    )
    try:
        _apply_pragmas(conn)
        if read_only:
            conn.execute("PRAGMA query_only=ON")
        yield conn
    finally:
        try:
            conn.close()
        except sqlite3.Error as e:
            log.warning("Error cerrando conexion SQLite: %s", e)


@contextmanager
def transaction(conn: sqlite3.Connection) -> Iterator[sqlite3.Connection]:
    conn.execute("BEGIN IMMEDIATE")
    try:
        yield conn
    except Exception:
        conn.execute("ROLLBACK")
        raise
    else:
        conn.execute("COMMIT")


def table_exists(conn: sqlite3.Connection, table_name: str) -> bool:
    cur = conn.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?",
        (table_name,),
    )
    return cur.fetchone() is not None


def row_count(conn: sqlite3.Connection, table_name: str) -> int:
    cur = conn.execute(f'SELECT COUNT(*) FROM "{table_name}"')
    (count,) = cur.fetchone()
    return int(count)
