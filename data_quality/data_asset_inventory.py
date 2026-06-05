"""
Data Asset Inventory – Módulo de descubrimiento y catalogación de activos de datos.

Genera un inventario estructurado (DataFrame) a partir de todos los archivos
tabulares (.xlsx / .csv) dentro de una carpeta, integrándose con el motor de
análisis ``excel_ai_agent``.

Uso como script::

    python -m data_quality.data_asset_inventory

o bien::

    python data_quality/data_asset_inventory.py
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd

from data_quality.excel_ai_agent import summarize_tabular_file, SummaryDict


# ─────────────────────────────────────────────────────────────
# CONSTANTES Y MAPEO DE DOMINIO
# ─────────────────────────────────────────────────────────────

_SUPPORTED_EXTENSIONS: set[str] = {".xlsx", ".csv"}

_DOMAIN_SPANISH_MAP: dict[str, str] = {
    "direccion_estrategia": "Dirección y Estrategia",
    "finanzas": "Finanzas",
    "contabilidad": "Contabilidad",
    "tesoreria": "Tesorería",
    "ventas": "Ventas",
    "compras": "Compras",
    "gastos": "Gastos",
    "clientes_crm": "Clientes y CRM",
    "proveedores": "Proveedores",
    "inventario_almacen": "Inventario y Almacén",
    "produccion_operaciones": "Producción y Operaciones",
    "logistica": "Logística",
    "recursos_humanos": "Recursos Humanos",
    "nominas": "Nóminas",
    "marketing": "Marketing",
    "atencion_cliente": "Atención al Cliente",
    "proyectos": "Proyectos",
    "activos_inmovilizado": "Activos e Inmovilizado",
    "calidad_compliance": "Calidad y Compliance",
    "it_sistemas": "IT y Sistemas",
    "legal": "Legal",
    "fiscal": "Fiscal",
    "mantenimiento": "Mantenimiento",
    "seguridad": "Seguridad",
    "investigacion_desarrollo": "Investigación y Desarrollo",
    "indeterminado": "Indeterminado",
}

_DATA_MODEL_SPANISH_MAP: dict[str, str] = {
    "transactional": "Transaccional",
    "master_data": "Maestro",
    "mixed": "Mixto",
}


# ─────────────────────────────────────────────────────────────
# FUNCIONES AUXILIARES
# ─────────────────────────────────────────────────────────────

def _map_domain_to_spanish(domain_key: str) -> str:
    """Convierte la clave interna de dominio a su etiqueta en español."""
    return _DOMAIN_SPANISH_MAP.get(domain_key, domain_key.replace("_", " ").title())


def _map_data_model_to_spanish(model_key: str) -> str:
    """Convierte la clave del modelo de datos a español."""
    return _DATA_MODEL_SPANISH_MAP.get(model_key, "Mixto")


def _source_label(extension: str) -> str:
    """Devuelve la etiqueta de fuente según la extensión."""
    return "Excel" if extension == ".xlsx" else "CSV"


def _determine_criticality(tipo: str, confidence: int) -> str:
    """Aplica heurísticas de criticidad según tipo de dato y confianza."""
    if confidence < 40:
        return "Baja"
    if tipo in ("Transaccional", "Maestro"):
        return "Alta"
    return "Media"


def _scan_tabular_files(folder: Path) -> list[Path]:
    """Devuelve todos los archivos tabulares válidos dentro de *folder*."""
    return sorted(
        f
        for f in folder.iterdir()
        if f.is_file()
        and f.suffix.lower() in _SUPPORTED_EXTENSIONS
        and not f.name.startswith("~$")
    )


def _extract_inventory_row(file_path: Path, summary: SummaryDict) -> dict[str, Any]:
    """Construye una fila del inventario a partir del resumen del agente AI."""
    structure = summary.get("structure", {})
    classification = summary.get("classification", {})

    domain_key: str = classification.get("likely_dataset_type", "indeterminado")
    confidence: int = int(classification.get("domain_confidence_score", 0))
    data_model: str = classification.get("data_model", "mixed")

    tipo = _map_data_model_to_spanish(data_model)
    area = _map_domain_to_spanish(domain_key)
    ext = file_path.suffix.lower()

    return {
        "Dataset": file_path.name,
        "Área": area,
        "Tipo": tipo,
        "Fuente": _source_label(ext),
        "Formato": ext,
        "Nº Filas": structure.get("total_rows", 0),
        "Nº Columnas": structure.get("total_columns", 0),
        "Frecuencia": "Desconocida",
        "Responsable": "No definido",
        "Uso": "No definido",
        "Criticidad": _determine_criticality(tipo, confidence),
        "Dominio Detectado": domain_key,
        "Confianza": confidence,
    }


# ─────────────────────────────────────────────────────────────
# FUNCIÓN PRINCIPAL
# ─────────────────────────────────────────────────────────────

def build_data_asset_inventory(folder_path: str | Path) -> pd.DataFrame:
    """
    Genera un inventario de activos de datos a partir de los archivos
    tabulares (.xlsx / .csv) encontrados en *folder_path*.

    Parameters
    ----------
    folder_path : str | Path
        Ruta a la carpeta que contiene los ficheros de datos.

    Returns
    -------
    pd.DataFrame
        DataFrame con las columnas del inventario de activos.

    Raises
    ------
    FileNotFoundError
        Si la carpeta no existe.
    ValueError
        Si la carpeta no contiene archivos tabulares.
    """
    folder = Path(folder_path)
    if not folder.exists() or not folder.is_dir():
        raise FileNotFoundError(f"La carpeta no existe o no es un directorio: {folder}")

    files = _scan_tabular_files(folder)
    if not files:
        raise ValueError(
            f"No se encontraron archivos .xlsx o .csv en la carpeta: {folder}"
        )

    rows: list[dict[str, Any]] = []
    for file_path in files:
        try:
            summary = summarize_tabular_file(file_path)
            rows.append(_extract_inventory_row(file_path, summary))
        except Exception as exc:  # noqa: BLE001
            # Registrar error pero continuar con el resto de archivos
            rows.append({
                "Dataset": file_path.name,
                "Área": "Error",
                "Tipo": "Error",
                "Fuente": _source_label(file_path.suffix.lower()),
                "Formato": file_path.suffix.lower(),
                "Nº Filas": 0,
                "Nº Columnas": 0,
                "Frecuencia": "Desconocida",
                "Responsable": "No definido",
                "Uso": "No definido",
                "Criticidad": "Baja",
                "Dominio Detectado": f"error: {exc}",
                "Confianza": 0,
            })

    return pd.DataFrame(rows)


# ─────────────────────────────────────────────────────────────
# EXPORTACIÓN A EXCEL
# ─────────────────────────────────────────────────────────────

def export_inventory_to_excel(df: pd.DataFrame, output_path: str | Path) -> None:
    """
    Exporta el inventario a un fichero Excel con formato limpio.

    Parameters
    ----------
    df : pd.DataFrame
        DataFrame del inventario (resultado de ``build_data_asset_inventory``).
    output_path : str | Path
        Ruta del fichero .xlsx de salida.
    """
    output_path = Path(output_path)
    sheet_name = "Data_Asset_Inventory"

    with pd.ExcelWriter(output_path, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name=sheet_name)

        worksheet = writer.sheets[sheet_name]

        # Ajustar ancho de columnas al contenido
        for col_idx, column in enumerate(df.columns, start=1):
            max_length = max(
                len(str(column)),
                df[column].astype(str).map(len).max() if not df[column].empty else 0,
            )
            adjusted_width = min(max_length + 4, 50)
            worksheet.column_dimensions[
                worksheet.cell(row=1, column=col_idx).column_letter
            ].width = adjusted_width

        # Cabecera con estilo
        from openpyxl.styles import Font, Alignment, PatternFill

        header_font = Font(bold=True, color="FFFFFF", size=11)
        header_fill = PatternFill(start_color="2F5496", end_color="2F5496", fill_type="solid")
        header_alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)

        for cell in worksheet[1]:
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = header_alignment

        # Alineación general del contenido
        content_alignment = Alignment(vertical="center", wrap_text=False)
        for row in worksheet.iter_rows(min_row=2, max_row=worksheet.max_row):
            for cell in row:
                cell.alignment = content_alignment

    print(f"✅ Inventario exportado a: {output_path}")


# ─────────────────────────────────────────────────────────────
# RESUMEN EJECUTIVO
# ─────────────────────────────────────────────────────────────

def generate_inventory_summary(df: pd.DataFrame) -> str:
    """
    Genera un resumen ejecutivo en español del inventario de activos de datos.

    Parameters
    ----------
    df : pd.DataFrame
        DataFrame del inventario.

    Returns
    -------
    str
        Texto del resumen en español profesional.
    """
    if df.empty:
        return "⚠️ El inventario está vacío. No se detectaron activos de datos."

    total_datasets = len(df)
    areas = df["Área"].unique().tolist()
    areas_display = [a for a in areas if a not in ("Error", "Indeterminado")]

    tipo_counts = df["Tipo"].value_counts()
    tipo_distribution = ", ".join(
        f"{tipo}: {count}" for tipo, count in tipo_counts.items()
    )

    # Riesgos
    low_confidence = df[df["Confianza"] < 40]
    error_rows = df[df["Área"] == "Error"]
    fragmented_areas = [
        a for a in areas_display
        if len(df[df["Área"] == a]) == 1
    ]

    lines: list[str] = [
        "=" * 70,
        "  INVENTARIO DE ACTIVOS DE DATOS – RESUMEN EJECUTIVO",
        "=" * 70,
        "",
        f"  Nº total de datasets analizados:  {total_datasets}",
        f"  Áreas funcionales detectadas:     {len(areas_display)}",
        f"     → {', '.join(areas_display) if areas_display else 'Ninguna detectada con certeza'}",
        "",
        f"  Distribución por tipo de dato:",
        f"     {tipo_distribution}",
        "",
        "  ── Principales riesgos ──",
    ]

    if len(low_confidence) > 0:
        datasets_low = ", ".join(low_confidence["Dataset"].tolist())
        lines.append(
            f"  ⚠ Baja confianza en clasificación ({len(low_confidence)} datasets): {datasets_low}"
        )

    if len(error_rows) > 0:
        datasets_err = ", ".join(error_rows["Dataset"].tolist())
        lines.append(
            f"  ❌ Error al procesar ({len(error_rows)} datasets): {datasets_err}"
        )

    if fragmented_areas:
        lines.append(
            f"  ⚠ Áreas con un solo dataset (posible fragmentación): {', '.join(fragmented_areas)}"
        )

    if len(low_confidence) == 0 and len(error_rows) == 0 and not fragmented_areas:
        lines.append("  ✅ No se detectaron riesgos significativos.")

    lines.extend(["", "=" * 70])

    return "\n".join(lines)


# ─────────────────────────────────────────────────────────────
# CLI
# ─────────────────────────────────────────────────────────────

def main() -> None:
    """Punto de entrada para ejecución como script."""
    folder = Path("raw_data")
    output_file = Path("Data_Asset_Inventory.xlsx")

    print("🔍 Construyendo inventario de activos de datos…")
    inventory_df = build_data_asset_inventory(folder)

    print()
    print(generate_inventory_summary(inventory_df))

    print()
    export_inventory_to_excel(inventory_df, output_file)

    print()
    print(inventory_df.to_string(index=False))


if __name__ == "__main__":
    main()
