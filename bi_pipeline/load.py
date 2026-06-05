from __future__ import annotations

import logging
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Iterable

import pandas as pd

from .config import settings
from .db import connect, row_count, transaction
from .schemas import SCHEMAS, TableSchema, all_schemas

log = logging.getLogger(__name__)


_SQLITE_TYPES: dict[str, str] = {
    "Int64": "INTEGER",
    "Int32": "INTEGER",
    "Float64": "REAL",
    "Float32": "REAL",
    "string": "TEXT",
    "boolean": "INTEGER",
}


def _sql_type(pandas_dtype: str) -> str:
    return _SQLITE_TYPES.get(pandas_dtype, "TEXT")


def _resolve_partition() -> Path | None:
    today = datetime.now(tz=settings.tz).strftime("%Y-%m-%d")
    today_folder = settings.raw_dir / today
    if today_folder.is_dir():
        return today_folder

    if not settings.raw_dir.is_dir():
        return None

    candidates = [p for p in settings.raw_dir.iterdir() if p.is_dir()]
    if not candidates:
        return None
    latest = max(candidates, key=lambda p: p.name)
    log.warning("No hay particion para hoy. Usando la ultima: %s", latest.name)
    return latest


def _find_source_file(partition: Path, schema: TableSchema) -> Path | None:
    candidates: list[Path] = []
    for p in partition.iterdir():
        if not p.is_file():
            continue
        if p.suffix.lower() not in {".csv", ".xlsx"}:
            continue
        base = p.stem.split("__", 1)[0].lower()
        if base == schema.source_stem.lower():
            candidates.append(p)
    if not candidates:
        return None
    return max(candidates, key=lambda p: p.stat().st_mtime)


def _read_frame(path: Path, schema: TableSchema) -> pd.DataFrame:
    read_kwargs = {
        "dtype": schema.dtypes,
        "parse_dates": list(schema.date_columns) or None,
        "dayfirst": False,
        "encoding": "utf-8",
    }
    if path.suffix.lower() == ".csv":
        return pd.read_csv(path, **read_kwargs)
    if path.suffix.lower() == ".xlsx":
        read_kwargs.pop("encoding", None)
        return pd.read_excel(path, **read_kwargs)
    raise ValueError(f"Formato no soportado: {path.suffix}")


def _validate(df: pd.DataFrame, schema: TableSchema, source: Path) -> None:
    missing = [c for c in schema.all_columns if c not in df.columns]
    if missing:
        raise ValueError(
            f"{source.name}: faltan columnas requeridas {missing}. "
            f"Presentes: {list(df.columns)}"
        )

    for col in schema.not_null:
        n_nulls = int(df[col].isna().sum())
        if n_nulls:
            raise ValueError(
                f"{source.name}: columna '{col}' tiene {n_nulls} valores NULL "
                "y esta marcada como NOT NULL."
            )

    pk_cols = list(schema.primary_key)
    duplicated = int(df.duplicated(subset=pk_cols).sum())
    if duplicated:
        raise ValueError(
            f"{source.name}: hay {duplicated} duplicados en PK {pk_cols}."
        )


def _drop_and_create(conn: sqlite3.Connection, schema: TableSchema) -> None:
    conn.execute(f'DROP TABLE IF EXISTS "{schema.table_name}"')

    cols_sql: list[str] = []
    for col, dtype in schema.dtypes.items():
        not_null = " NOT NULL" if col in schema.not_null else ""
        cols_sql.append(f'"{col}" {_sql_type(dtype)}{not_null}')
    for col in schema.date_columns:
        not_null = " NOT NULL" if col in schema.not_null else ""
        cols_sql.append(f'"{col}" TEXT{not_null}')

    pk = ", ".join(f'"{c}"' for c in schema.primary_key)
    cols_sql.append(f"PRIMARY KEY ({pk})")

    ddl = f'CREATE TABLE "{schema.table_name}" (\n  {",".join(cols_sql)}\n)'
    conn.execute(ddl)


def _rows_iter(df: pd.DataFrame, schema: TableSchema) -> Iterable[tuple]:
    ordered_cols = list(schema.dtypes.keys()) + list(schema.date_columns)
    for col in schema.date_columns:
        df[col] = pd.to_datetime(df[col], errors="coerce").dt.strftime("%Y-%m-%d")
        df[col] = df[col].where(df[col].notna(), None)

    clean = df[ordered_cols].astype(object).where(df[ordered_cols].notna(), None)
    yield from (tuple(row) for row in clean.itertuples(index=False, name=None))


def _insert_batched(
    conn: sqlite3.Connection, schema: TableSchema, df: pd.DataFrame
) -> int:
    ordered_cols = list(schema.dtypes.keys()) + list(schema.date_columns)
    placeholders = ", ".join("?" * len(ordered_cols))
    col_list = ", ".join(f'"{c}"' for c in ordered_cols)
    sql = f'INSERT INTO "{schema.table_name}" ({col_list}) VALUES ({placeholders})'

    total = 0
    batch: list[tuple] = []
    for row in _rows_iter(df, schema):
        batch.append(row)
        if len(batch) >= settings.batch_size:
            conn.executemany(sql, batch)
            total += len(batch)
            batch.clear()
    if batch:
        conn.executemany(sql, batch)
        total += len(batch)
    return total


def load_tables() -> dict[str, int]:
    partition = _resolve_partition()
    if partition is None:
        log.error("No hay carpetas en %s. Ejecuta primero 'ingest'.",
                  settings.raw_dir)
        return {}

    log.info("Cargando modelo BI desde %s", partition)

    prepared: list[tuple[TableSchema, pd.DataFrame, Path]] = []
    for schema in all_schemas():
        source = _find_source_file(partition, schema)
        if source is None:
            msg = f"Sin fichero para '{schema.source_stem}' en {partition.name}"
            if settings.strict:
                raise FileNotFoundError(msg)
            log.warning(msg + " (saltando en modo no estricto)")
            continue
        try:
            df = _read_frame(source, schema)
            _validate(df, schema, source)
        except (ValueError, pd.errors.ParserError) as e:
            log.error("Validacion fallida para %s: %s", source.name, e)
            if settings.strict:
                raise
            continue
        prepared.append((schema, df, source))
        log.info("  %s ok (%d filas desde %s)",
                 schema.table_name, len(df), source.name)

    if not prepared:
        log.error("Nada que cargar. Abortando.")
        return {}

    written: dict[str, int] = {}
    with connect() as conn, transaction(conn):
        for schema, df, source in prepared:
            _drop_and_create(conn, schema)
            n = _insert_batched(conn, schema, df)
            written[schema.table_name] = n
            log.info("  %s: %d filas insertadas", schema.table_name, n)

    with connect(read_only=True) as conn:
        for table, expected in written.items():
            got = row_count(conn, table)
            if got != expected:
                log.error("Desajuste en %s: esperado %d, en DB %d",
                          table, expected, got)
            else:
                log.info("  %s verificada (%d filas)", table, got)

    return written
