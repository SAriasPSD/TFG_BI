from __future__ import annotations

import importlib
import os
import sqlite3
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path


CLIENTES_CSV = textwrap.dedent(
    """\
    id_cliente,nombre,ciudad,pais,fecha_alta,segmento
    1,Cliente A,Madrid,Espana,2023-11-24,Empresa
    2,Cliente B,Valencia,Espana,2024-01-15,Empresa
    3,Cliente C,Sevilla,Espana,2024-03-10,Particular
    """
)

PRODUCTOS_CSV = textwrap.dedent(
    """\
    id_producto,nombre_producto,categoria,precio_base,coste
    1,Producto 1,Oficina,249.23,145.02
    2,Producto 2,Oficina,24.22,14.55
    """
)

VENTAS_CSV = textwrap.dedent(
    """\
    id_venta,fecha,id_cliente,id_producto,cantidad,precio_unitario,total
    1,2024-01-05,1,1,2,249.23,498.46
    2,2024-02-10,2,2,5,24.22,121.10
    """
)

GASTOS_CSV = textwrap.dedent(
    """\
    id_gasto,fecha,tipo_gasto,proveedor,importe
    1,2024-01-27,Logistica,Microsoft,4623.47
    """
)

EMPLEADOS_CSV = textwrap.dedent(
    """\
    id_empleado,nombre,departamento,salario,fecha_contratacion
    1,Empleado 1,Marketing,39866.28,2023-05-23
    """
)


class PipelineSmokeTest(unittest.TestCase):

    @classmethod
    def _install_project(cls, root: Path) -> None:
        (root / "data").mkdir()
        (root / "data" / "clientes.csv").write_text(CLIENTES_CSV, encoding="utf-8")
        (root / "data" / "productos.csv").write_text(PRODUCTOS_CSV, encoding="utf-8")
        (root / "data" / "testventas.csv").write_text(VENTAS_CSV, encoding="utf-8")
        (root / "data" / "gastos.csv").write_text(GASTOS_CSV, encoding="utf-8")
        (root / "data" / "testempleados.csv").write_text(
            EMPLEADOS_CSV, encoding="utf-8"
        )

    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self._install_project(self.root)

        os.environ["BI_DB_PATH"] = str(self.root / "bi.db")
        os.environ["BI_LANDING_DIR"] = str(self.root / "data")
        os.environ["BI_RAW_DIR"] = str(self.root / "raw_data")
        os.environ["BI_LOG_DIR"] = str(self.root / "logs")
        os.environ["BI_LOG_LEVEL"] = "WARNING"
        os.environ["BI_STRICT"] = "1"

        for m in list(sys.modules):
            if m.startswith("bi_pipeline"):
                del sys.modules[m]

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_end_to_end(self) -> None:
        ingest = importlib.import_module("bi_pipeline.ingest")
        load = importlib.import_module("bi_pipeline.load")
        schemas = importlib.import_module("bi_pipeline.schemas")

        copied = ingest.ingest_files()
        self.assertEqual(copied, 5)

        self.assertEqual(ingest.ingest_files(), 0)

        written = load.load_tables()
        expected_tables = {s.table_name for s in schemas.all_schemas()}
        self.assertEqual(set(written.keys()), expected_tables)

        db = Path(os.environ["BI_DB_PATH"])
        with sqlite3.connect(db) as conn:
            cur = conn.execute('SELECT COUNT(*) FROM fact_ventas')
            self.assertEqual(cur.fetchone()[0], 2)
            cur = conn.execute('SELECT COUNT(*) FROM dim_clientes')
            self.assertEqual(cur.fetchone()[0], 3)

    def test_validation_rejects_missing_column(self) -> None:
        (self.root / "data" / "clientes.csv").write_text(
            "id_cliente,nombre\n1,X\n", encoding="utf-8"
        )
        ingest = importlib.import_module("bi_pipeline.ingest")
        load = importlib.import_module("bi_pipeline.load")
        ingest.ingest_files()
        with self.assertRaises(ValueError):
            load.load_tables()


if __name__ == "__main__":
    unittest.main()
