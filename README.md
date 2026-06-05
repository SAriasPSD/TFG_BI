# CBI – Repositorio técnico del TFG

**Trabajo Fin de Grado · Curso 2025/2026**
Daniel Pascual Moreno · Sergio Arias Rodríguez
Tutora: Tiziana Priede Bergamini
Grado en Gestión Empresarial basada en Análisis de Datos / Doble Grado BA+ADE

---

## 1. Qué hay en este repositorio

Este repositorio contiene los dos componentes técnicos descritos en el
capítulo 6 del TFG, *Implementación técnica*. Ambos conviven en el
mismo árbol pero no se solapan a nivel funcional:

1. **Motor de Data Discovery** — `data_quality/` + `app.py`
   Aplicación Streamlit que analiza un ecosistema de datos en bruto y
   produce: perfil estructural por fichero, clasificación funcional por
   dominio, análisis de relaciones entre tablas, inventario de activos
   de datos y encuesta de madurez analítica. Soporta la **fase
   Discovery** del servicio.

2. **ETL de implantación** — `bi_pipeline/`
   Paquete que ingiere los CSV del cliente, valida cada fichero contra
   un contrato declarado, carga el modelo dimensional en SQLite de
   forma transaccional y deja la base lista para conectar Power BI por
   ODBC. Soporta la **fase Foundation** del servicio.

## 2. Estructura del repositorio

```
TFG_CBI_entrega/
├── README.md                          este fichero
├── requirements.txt                   dependencias Python
├── .env.example                       plantilla de variables de entorno
│
├── app.py                             Streamlit del motor de Discovery
├── bi_database.db                     SQLite con el modelo cargado
├── Data_Asset_Inventory.xlsx          entregable real del motor (NorelMad)
│
├── data/                              landing: CSV exportados por el cliente
│   ├── clientes.csv
│   ├── productos.csv
│   ├── testempleados.csv
│   ├── testventas.csv
│   ├── gastos.csv
│   └── survey_results.csv
│
├── raw_data/                          capa raw: copia inmutable particionada
│   └── 2026-06-05/                    (la fecha es un ejemplo)
│       ├── clientes.csv
│       ├── productos.csv
│       ├── testempleados.csv
│       ├── testventas.csv
│       └── gastos.csv
│
├── bi_pipeline/                       paquete ETL
│   ├── __init__.py
│   ├── __main__.py                    permite `python -m bi_pipeline ...`
│   ├── cli.py                         comandos: ingest / load / run / status
│   ├── config.py                      lectura del .env y settings
│   ├── schemas.py                     contrato de cada tabla (PK, dtypes, NN)
│   ├── ingest.py                      copia idempotente data/ -> raw_data/
│   ├── manifest.py                    manifest.json con SHA-256
│   ├── db.py                          conexión SQLite + WAL + transacción
│   ├── load.py                        validación contractual y carga
│   └── logging_conf.py                logging estructurado y rotatorio
│
├── data_quality/                      motor de Discovery
│   ├── __init__.py
│   ├── universal_quality_engine.py    perfil estructural y score de calidad
│   ├── excel_ai_agent.py              clasificación funcional y ecosistema
│   ├── data_asset_inventory.py        consolidación del inventario
│   └── scalable_quality_engine.py     reglas de calidad reutilizables
│
├── tests/
│   ├── __init__.py
│   └── test_pipeline.py               smoke tests end-to-end con unittest
│
└── logs/
    └── pipeline.log                   log de ejecución de ejemplo
```

## 3. Cómo ejecutarlo

Requiere Python 3.12 o superior.

```bash
# Crear y activar entorno virtual
python -m venv .venv
source .venv/bin/activate              # Windows: .venv\Scripts\activate

# Instalar dependencias
pip install -r requirements.txt

# Copiar plantilla de configuración
cp .env.example .env
```

### Motor de Data Discovery

```bash
streamlit run app.py
```

Abre la interfaz en `http://localhost:8501` con los cuatro modos de
análisis descritos en el apartado 6.2.7 del TFG: análisis de archivo
individual, análisis del ecosistema completo, generación del inventario
de activos y encuesta de madurez data-driven.

### ETL de implantación

```bash
# Pipeline completo: ingesta + carga
python -m bi_pipeline run

# O por fases
python -m bi_pipeline ingest           # data/ -> raw_data/<fecha>/
python -m bi_pipeline load             # raw_data/<fecha>/ -> SQLite
python -m bi_pipeline status           # filas por tabla en la DB
```

### Pruebas automatizadas

```bash
python -m unittest discover -s tests
```

## 4. Trazabilidad TFG ↔ código

| Apartado del PDF                                | Carpeta / fichero                       |
|-------------------------------------------------|-----------------------------------------|
| 6.2.2 Exploración estructural                   | `data_quality/universal_quality_engine.py` |
| 6.2.3 Clasificación funcional por dominio       | `data_quality/excel_ai_agent.py`        |
| 6.2.4 Análisis del ecosistema                   | `data_quality/excel_ai_agent.py`        |
| 6.2.5 Inventario de activos                     | `data_quality/data_asset_inventory.py`  |
| 6.2.7 Capa de presentación Streamlit            | `app.py`                                |
| 6.3.1 Arquitectura general del ETL              | `bi_pipeline/`                          |
| 6.3.3 Ingesta idempotente con SHA-256           | `bi_pipeline/ingest.py` + `manifest.py` |
| 6.3.4 Validación contractual                    | `bi_pipeline/load.py` + `schemas.py`    |
| 6.3.5 Carga transaccional y WAL                 | `bi_pipeline/db.py`                     |
| 6.3.6 Validación mediante tests automatizados   | `tests/test_pipeline.py`                |
| 6.3.7 Conexión a Power BI vía ODBC              | `bi_database.db` (entrega externa .pbix)|

## 5. Modelo de datos cargado

Tras `python -m bi_pipeline run`, la base de datos `bi_database.db`
contiene el modelo en estrella simplificado descrito en el apartado 8.4:

| Tabla           | Rol       | Clave primaria | Filas (NorelMad) |
|-----------------|-----------|----------------|------------------|
| `dim_clientes`  | Dimensión | id_cliente     | 120              |
| `dim_productos` | Dimensión | id_producto    | 200              |
| `dim_empleados` | Dimensión | id_empleado    | 8                |
| `fact_ventas`   | Hecho     | id_venta       | 3.105            |
| `fact_gastos`   | Hecho     | id_gasto       | 426              |

## 6. Declaración sobre el uso de IA

El código incluido en este repositorio se ha construido con apoyo de
herramientas de Inteligencia Artificial, siguiendo los principios y la
declaración formal recogidos en el capítulo 15 del TFG. Las decisiones
de arquitectura, el contrato de datos, las reglas de validación y la
narrativa de negocio son aportación propia de los autores.
