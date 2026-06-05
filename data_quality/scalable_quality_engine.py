from __future__ import annotations

from pathlib import Path
from typing import Dict, Any
import pandas as pd
import numpy as np
import re

# ==========================
# CONFIGURACIÓN DINÁMICA
# ==========================

CONFIG = {
    "column_aliases": {
        "invoice_number": ["nº factura", "numero factura", "invoice no", "invoice_number"],
        "date": ["fecha", "date"],
        "amount": ["importe", "total", "amount"],
        "quantity": ["cantidad", "qty"],
        "price": ["precio", "unit price"],
        "cif": ["cif", "vat", "tax_id"],
    },
    "business_rules": {
        "check_duplicate_business_key": True,
        "check_invalid_cif": True,
        "check_negative_amounts": True,
    }
}


# ==========================
# UTILIDADES
# ==========================

def normalize_column_name(col: str) -> str:
    return col.strip().lower()


def map_columns(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df.columns = [normalize_column_name(c) for c in df.columns]

    mapped_columns = {}
    for standard_name, aliases in CONFIG["column_aliases"].items():
        for alias in aliases:
            if alias in df.columns:
                mapped_columns[alias] = standard_name

    return df.rename(columns=mapped_columns)


# ==========================
# PROFILING GENÉRICO
# ==========================

def profile_dataset(df: pd.DataFrame) -> Dict[str, Any]:
    rows = len(df)
    null_pct = df.isna().mean() * 100
    duplicate_rows = df.duplicated().sum()

    return {
        "rows": rows,
        "columns": len(df.columns),
        "null_pct_avg": float(null_pct.mean()),
        "duplicate_rows": int(duplicate_rows)
    }


# ==========================
# VALIDACIONES GENÉRICAS
# ==========================

def validate_dataset(df: pd.DataFrame) -> Dict[str, Any]:
    results = {}

    if CONFIG["business_rules"]["check_duplicate_business_key"]:
        if "invoice_number" in df.columns:
            results["duplicate_invoice_number"] = int(
                df["invoice_number"].duplicated(keep=False).sum()
            )

    if CONFIG["business_rules"]["check_invalid_cif"]:
        if "cif" in df.columns:
            pattern = r"^[A-Z]\d{8}$"
            invalid = df["cif"].astype(str).str.upper().str.strip()
            results["invalid_cif"] = int(
                (~invalid.str.match(pattern, na=False)).sum()
            )

    if CONFIG["business_rules"]["check_negative_amounts"]:
        if "amount" in df.columns:
            numeric_amount = pd.to_numeric(df["amount"], errors="coerce")
            results["negative_amounts"] = int((numeric_amount < 0).sum())

    return results


# ==========================
# SCORING ENGINE
# ==========================

def compute_quality_score(profile: Dict[str, Any], validations: Dict[str, Any]) -> float:
    rows = max(profile["rows"], 1)

    penalty_null = min(35, profile["null_pct_avg"] * 0.5)
    penalty_dup = min(25, (profile["duplicate_rows"] / rows) * 100)
    penalty_rules = min(40, (sum(validations.values()) / rows) * 100)

    score = 100 - penalty_null - penalty_dup - penalty_rules
    return round(float(np.clip(score, 0, 100)), 2)


# ==========================
# MOTOR PRINCIPAL
# ==========================

def run_quality_engine(raw_folder: str = "raw_data", output_file: str = "Scalable_Quality_Report.xlsx"):

    raw_path = Path(raw_folder)
    if not raw_path.exists():
        raise FileNotFoundError(f"Folder not found: {raw_path}")

    summary = []

    with pd.ExcelWriter(output_file, engine="openpyxl") as writer:

        for file in raw_path.glob("*.xlsx"):
            df = pd.read_excel(file)
            df = map_columns(df)

            profile = profile_dataset(df)
            validations = validate_dataset(df)
            score = compute_quality_score(profile, validations)

            summary.append({
                "Dataset": file.name,
                "Rows": profile["rows"],
                "Columns": profile["columns"],
                "Avg Null %": round(profile["null_pct_avg"], 2),
                "Duplicate Rows": profile["duplicate_rows"],
                "Validation Issues": sum(validations.values()),
                "Quality Score (0-100)": score
            })

            profile_df = pd.DataFrame([profile])
            validation_df = pd.DataFrame(
                [{"Check": k, "Value": v} for k, v in validations.items()]
            )

            profile_df.to_excel(writer, sheet_name=f"Profile_{file.stem}"[:31], index=False)
            validation_df.to_excel(writer, sheet_name=f"Issues_{file.stem}"[:31], index=False)

        summary_df = pd.DataFrame(summary)
        summary_df.to_excel(writer, sheet_name="Summary", index=False)

    print(f"\nScalable Quality Report generated at: {Path(output_file).resolve()}")


if __name__ == "__main__":
    run_quality_engine()