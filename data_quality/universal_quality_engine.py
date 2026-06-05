from __future__ import annotations

from pathlib import Path
import pandas as pd
import numpy as np


# ==========================
# UTILIDADES
# ==========================

def normalize_headers(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df.columns = [str(c).strip() for c in df.columns]
    return df


def detect_similar_columns(columns):
    normalized = [c.lower().replace(" ", "") for c in columns]
    duplicates = {}
    for i, col1 in enumerate(normalized):
        for j, col2 in enumerate(normalized):
            if i != j and col1 == col2:
                duplicates.setdefault(columns[i], []).append(columns[j])
    return duplicates


# ==========================
# PROFILING ESTRUCTURAL
# ==========================

def profile_structure(df: pd.DataFrame) -> dict:

    total_rows = len(df)
    total_cols = len(df.columns)

    null_pct = df.isna().mean() * 100
    rows_with_nulls = (df.isna().any(axis=1)).mean() * 100

    duplicate_rows = df.duplicated().sum()
    fully_empty_rows = df.isna().all(axis=1).sum()

    empty_columns = df.columns[df.isna().all()].tolist()

    constant_columns = [
        col for col in df.columns
        if df[col].nunique(dropna=True) <= 1
    ]

    type_inconsistency = {}
    for col in df.columns:
        types = df[col].dropna().map(type).unique()
        if len(types) > 1:
            type_inconsistency[col] = len(types)

    length_variability = {}
    for col in df.select_dtypes(include="object"):
        lengths = df[col].dropna().astype(str).map(len)
        if lengths.std() > 10:  # umbral arbitrario
            length_variability[col] = float(lengths.std())

    return {
        "rows": total_rows,
        "columns": total_cols,
        "avg_null_pct": float(null_pct.mean()),
        "rows_with_null_pct": float(rows_with_nulls),
        "duplicate_rows": int(duplicate_rows),
        "fully_empty_rows": int(fully_empty_rows),
        "empty_columns": empty_columns,
        "constant_columns": constant_columns,
        "type_inconsistency": type_inconsistency,
        "length_variability": length_variability,
    }


# ==========================
# SCORING UNIVERSAL
# ==========================

def compute_structural_score(profile: dict) -> float:

    rows = max(profile["rows"], 1)

    penalty_null = min(30, profile["avg_null_pct"] * 0.5)
    penalty_dup = min(20, (profile["duplicate_rows"] / rows) * 100)
    penalty_empty_rows = min(10, (profile["fully_empty_rows"] / rows) * 100)
    penalty_constant = min(10, len(profile["constant_columns"]) * 2)
    penalty_types = min(15, len(profile["type_inconsistency"]) * 3)
    penalty_empty_cols = min(15, len(profile["empty_columns"]) * 5)

    score = 100 - (
        penalty_null
        + penalty_dup
        + penalty_empty_rows
        + penalty_constant
        + penalty_types
        + penalty_empty_cols
    )

    return float(np.clip(round(score, 2), 0, 100))


# ==========================
# MOTOR PRINCIPAL
# ==========================

def run_universal_quality_engine(raw_folder: str = "raw_data"):

    raw_path = Path(raw_folder)
    if not raw_path.exists():
        raise FileNotFoundError(f"Folder not found: {raw_path}")

    results = []

    for file in raw_path.glob("*.xlsx"):
        df = pd.read_excel(file)
        df = normalize_headers(df)

        similar_cols = detect_similar_columns(df.columns.tolist())
        profile = profile_structure(df)
        score = compute_structural_score(profile)

        results.append({
            "Dataset": file.name,
            "Rows": profile["rows"],
            "Columns": profile["columns"],
            "Avg Null %": round(profile["avg_null_pct"], 2),
            "Duplicate Rows": profile["duplicate_rows"],
            "Empty Columns": len(profile["empty_columns"]),
            "Constant Columns": len(profile["constant_columns"]),
            "Type Inconsistencies": len(profile["type_inconsistency"]),
            "Structural Score (0-100)": score
        })

        print(f"\nDataset: {file.name}")
        print(profile)
        print(f"Structural Score: {score}")

    return pd.DataFrame(results)


if __name__ == "__main__":
    summary = run_universal_quality_engine()
    print("\nSummary:")
    print(summary)

    