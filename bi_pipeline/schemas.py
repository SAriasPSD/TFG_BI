from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal

TableRole = Literal["fact", "dim"]


@dataclass(frozen=True)
class TableSchema:
    source_stem: str
    table_name: str
    role: TableRole
    primary_key: tuple[str, ...]
    dtypes: dict[str, str]
    date_columns: tuple[str, ...] = ()
    not_null: tuple[str, ...] = field(default_factory=tuple)

    @property
    def all_columns(self) -> tuple[str, ...]:
        return tuple(self.dtypes.keys()) + self.date_columns


SCHEMAS: dict[str, TableSchema] = {
    "clientes": TableSchema(
        source_stem="clientes",
        table_name="dim_clientes",
        role="dim",
        primary_key=("id_cliente",),
        dtypes={
            "id_cliente": "Int64",
            "nombre": "string",
            "ciudad": "string",
            "pais": "string",
            "segmento": "string",
        },
        date_columns=("fecha_alta",),
        not_null=("id_cliente", "nombre"),
    ),
    "productos": TableSchema(
        source_stem="productos",
        table_name="dim_productos",
        role="dim",
        primary_key=("id_producto",),
        dtypes={
            "id_producto": "Int64",
            "nombre_producto": "string",
            "categoria": "string",
            "precio_base": "Float64",
            "coste": "Float64",
        },
        not_null=("id_producto", "nombre_producto"),
    ),
    "empleados": TableSchema(
        source_stem="testempleados",
        table_name="dim_empleados",
        role="dim",
        primary_key=("id_empleado",),
        dtypes={
            "id_empleado": "Int64",
            "nombre": "string",
            "departamento": "string",
            "salario": "Float64",
        },
        date_columns=("fecha_contratacion",),
        not_null=("id_empleado", "nombre"),
    ),
    "ventas": TableSchema(
        source_stem="testventas",
        table_name="fact_ventas",
        role="fact",
        primary_key=("id_venta",),
        dtypes={
            "id_venta": "Int64",
            "id_cliente": "Int64",
            "id_producto": "Int64",
            "cantidad": "Int64",
            "precio_unitario": "Float64",
            "total": "Float64",
        },
        date_columns=("fecha",),
        not_null=("id_venta", "fecha", "id_cliente", "id_producto"),
    ),
    "gastos": TableSchema(
        source_stem="gastos",
        table_name="fact_gastos",
        role="fact",
        primary_key=("id_gasto",),
        dtypes={
            "id_gasto": "Int64",
            "tipo_gasto": "string",
            "proveedor": "string",
            "importe": "Float64",
        },
        date_columns=("fecha",),
        not_null=("id_gasto", "fecha", "importe"),
    ),
}


def schema_for_stem(stem: str) -> TableSchema | None:
    stem_norm = stem.strip().lower()
    for s in SCHEMAS.values():
        if s.source_stem.lower() == stem_norm:
            return s
    return None


def all_schemas() -> list[TableSchema]:
    return sorted(SCHEMAS.values(), key=lambda s: (s.role != "dim", s.table_name))
