from __future__ import annotations

import argparse
import logging
import sys

from .config import settings
from .db import connect, row_count, table_exists
from .ingest import ingest_files
from .load import load_tables
from .logging_conf import setup_logging
from .schemas import all_schemas

log = logging.getLogger("bi_pipeline.cli")


def _cmd_ingest(_: argparse.Namespace) -> int:
    ingest_files()
    return 0


def _cmd_load(_: argparse.Namespace) -> int:
    written = load_tables()
    return 0 if written else 1


def _cmd_run(_: argparse.Namespace) -> int:
    ingest_files()
    written = load_tables()
    return 0 if written else 1


def _cmd_status(_: argparse.Namespace) -> int:
    log.info("Estado de %s:", settings.db_path)
    with connect(read_only=True) as conn:
        for schema in all_schemas():
            if table_exists(conn, schema.table_name):
                n = row_count(conn, schema.table_name)
                log.info("  %-20s %8d filas", schema.table_name, n)
            else:
                log.info("  %-20s (no existe)", schema.table_name)
    return 0


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="bi_pipeline",
        description="Pipeline ETL del TFG (landing -> raw -> SQLite).",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("ingest", help="Copia data/ a raw_data/<fecha>/").set_defaults(
        func=_cmd_ingest
    )
    sub.add_parser("load", help="Carga raw_data/<fecha>/ a SQLite").set_defaults(
        func=_cmd_load
    )
    sub.add_parser("run", help="Ejecuta ingest + load").set_defaults(func=_cmd_run)
    sub.add_parser("status", help="Muestra filas por tabla en la DB").set_defaults(
        func=_cmd_status
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    setup_logging()
    log.info("=== bi_pipeline %s ===", _version())
    log.info("Root=%s  DB=%s  TZ=%s  strict=%s",
             settings.root, settings.db_path, settings.tz.key, settings.strict)

    parser = _build_parser()
    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except Exception:
        log.exception("Pipeline abortado por excepcion.")
        return 2


def _version() -> str:
    from . import __version__
    return __version__


if __name__ == "__main__":
    sys.exit(main())
