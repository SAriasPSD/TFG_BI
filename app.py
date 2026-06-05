from pathlib import Path
import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from data_quality.universal_quality_engine import (
    normalize_headers,
    detect_similar_columns,
    profile_structure,
    compute_structural_score,
)
from data_quality.excel_ai_agent import summarize_excel_file
from data_quality.excel_ai_agent import analyze_data_ecosystem
from data_quality.excel_ai_agent import load_tabular_file
from data_quality.data_asset_inventory import (
    build_data_asset_inventory,
    export_inventory_to_excel,
    generate_inventory_summary,
)

# ==========================
# CONFIGURACIÓN STREAMLIT
# ==========================

st.set_page_config(layout="wide")

# 🔹 Forzar texto negro oscuro
st.markdown("""
<style>
html, body, [class*="css"]  {
    color: #1a1a1a !important;
}

h1, h2, h3, h4, h5, h6 {
    color: #1a1a1a !important;
}

.stMarkdown, .stText, .stCaption {
    color: #1a1a1a !important;
}

div[data-testid="stMetricValue"] {
    color: #1a1a1a !important;
}

div[data-testid="stMetricLabel"] {
    color: #1a1a1a !important;
}
</style>
""", unsafe_allow_html=True)

st.title("📊 Universal Structural Data Quality Scanner")
st.caption("Constructora BI – Motor universal estructural agnóstico de dominio")

analysis_mode = st.sidebar.radio(
    "Modo de análisis",
    ["Archivo individual", "Ecosistema completo", "Inventario de Activos", "Encuesta de madurez"],
)


# ==========================
# MOTOR UNIVERSAL
# ==========================

def run_assessment():

    summary_rows = []
    detailed_results = {}

    BASE_FOLDER = Path("raw_data")
    if not BASE_FOLDER.exists() or not BASE_FOLDER.is_dir():
        return pd.DataFrame(summary_rows), detailed_results

    tabular_files = sorted(
        [
            file for file in BASE_FOLDER.rglob("*")
            if file.is_file() and file.suffix.lower() in {".xlsx", ".csv"}
        ]
    )

    for file in tabular_files:

        # Ignorar reportes generados
        if "report" in file.name.lower():
            continue

        # Ignorar archivos temporales Excel
        if file.name.startswith("~$"):
            continue

        try:
            sheet_map = load_tabular_file(file)
            df = next(iter(sheet_map.values()))
        except Exception:
            continue

        df = normalize_headers(df)

        similar_cols = detect_similar_columns(df.columns.tolist())
        profile = profile_structure(df)
        score = compute_structural_score(profile)

        summary_rows.append({
            "Dataset": str(file),
            "Rows": profile["rows"],
            "Columns": profile["columns"],
            "Avg Null %": round(profile["avg_null_pct"], 2),
            "Duplicate Rows": profile["duplicate_rows"],
            "Empty Columns": len(profile["empty_columns"]),
            "Constant Columns": len(profile["constant_columns"]),
            "Type Inconsistencies": len(profile["type_inconsistency"]),
            "Structural Score": score
        })

        ai_summary = None
        try:
            ai_summary = summarize_excel_file(file)
        except Exception as exc:
            ai_summary = {
                "executive_summary": f"Resumen no disponible: {exc}",
                "technical_summary": "El archivo no pudo analizarse con el módulo de descubrimiento AI.",
                "structure": {},
                "quality": {},
                "classification": {},
            }

        detailed_results[str(file)] = {
            "profile": profile,
            "similar_columns": similar_cols,
            "ai_summary": ai_summary,
        }

    return pd.DataFrame(summary_rows), detailed_results


@st.cache_data(show_spinner=False)
def run_ecosystem_assessment(folder_path: str):
    return analyze_data_ecosystem(folder_path)


def render_individual_mode():
    summary_df, detailed = run_assessment()

    if summary_df.empty:
        st.warning("No se detectaron archivos .xlsx o .csv en la carpeta 'raw_data'.")
        return

    col1, col2 = st.columns(2)

    col1.metric(
        "Puntuación estructural media",
        f"{summary_df['Structural Score'].mean():.2f}"
    )

    col2.metric(
        "Total de filas duplicadas",
        int(summary_df["Duplicate Rows"].sum())
    )

    def classify(score):
        if score < 60:
            return "Bajo"
        elif score < 80:
            return "Medio"
        return "Alto"

    summary_df["Nivel de Calidad"] = summary_df["Structural Score"].apply(classify)

    fig = px.bar(
        summary_df.sort_values("Structural Score"),
        x="Dataset",
        y="Structural Score",
        color="Nivel de Calidad",
        color_discrete_map={
            "Bajo": "#d62728",
            "Medio": "#ff7f0e",
            "Alto": "#2ca02c",
        },
        text="Structural Score",
        range_y=[0, 100]
    )

    fig.update_traces(
        texttemplate="%{text:.2f}",
        textposition="outside",
        textfont=dict(color="#1a1a1a", size=13)
    )

    fig.update_layout(
        plot_bgcolor="white",
        paper_bgcolor="white",
        font=dict(color="#1a1a1a"),
        xaxis_title="Dataset",
        yaxis_title="Puntuación estructural (0-100)"
    )

    st.plotly_chart(fig, use_container_width=True)

    st.subheader("📂 Detalle por dataset")

    selected_dataset = st.selectbox("Selecciona un dataset", summary_df["Dataset"])

    if selected_dataset:
        profile_data = detailed[selected_dataset]["profile"]
        similar_cols = detailed[selected_dataset]["similar_columns"]
        ai_summary = detailed[selected_dataset].get("ai_summary", {})
        classification = ai_summary.get("classification", {})

        st.markdown("### Perfil estructural")
        st.json(profile_data)

        st.markdown("### Nombres de columna similares")
        if similar_cols:
            st.json(similar_cols)
        else:
            st.success("No se detectaron nombres de columna similares.")

        st.markdown("### 🤖 Resumen ejecutivo")
        st.write(ai_summary.get("executive_summary", "No hay resumen ejecutivo disponible."))

        st.markdown("### 🛠️ Resumen técnico")
        st.write(ai_summary.get("technical_summary", "No hay resumen técnico disponible."))

        st.markdown("### Área funcional detectada")
        domain_key = classification.get("likely_dataset_type", "indeterminado")
        st.write(
            f"**{_map_domain_to_spanish(domain_key)}** "
            f"(confianza: {classification.get('domain_confidence_level', 'bajo')} - "
            f"{classification.get('domain_confidence_score', 0)}/100)"
        )
        top_keywords = classification.get("top_detected_keywords", [])
        if top_keywords:
            st.write(f"Términos de soporte: {', '.join(top_keywords[:6])}")

        content_summary = ai_summary.get("content_summary", {})
        if content_summary:
            st.markdown("### 📘 Resumen de contenido del libro")
            st.write(content_summary.get("workbook_summary", "No hay resumen de libro disponible."))

            st.markdown("### 📄 Resumen de contenido de hoja")
            sheet_summaries = content_summary.get("sheets", {})
            first_sheet_summary = next(iter(sheet_summaries.values()), None)
            st.write(
                first_sheet_summary
                if first_sheet_summary
                else "No hay resumen de contenido de hoja disponible para este dataset."
            )

        st.markdown("### Clasificación AI")
        st.json(classification)

    st.markdown("---")
    st.dataframe(summary_df, use_container_width=True)


def _map_domain_to_spanish(domain_key: str) -> str:
    mapping = {
        "direccion_estrategia": "dirección y estrategia",
        "finanzas": "finanzas",
        "contabilidad": "contabilidad",
        "tesoreria": "tesorería",
        "ventas": "ventas",
        "compras": "compras",
        "gastos": "gastos",
        "clientes_crm": "clientes y CRM",
        "proveedores": "proveedores",
        "inventario_almacen": "inventario y almacén",
        "produccion_operaciones": "producción y operaciones",
        "logistica": "logística",
        "recursos_humanos": "recursos humanos",
        "nominas": "nóminas",
        "marketing": "marketing",
        "atencion_cliente": "atención al cliente",
        "proyectos": "proyectos",
        "activos_inmovilizado": "activos e inmovilizado",
        "calidad_compliance": "calidad y compliance",
        "it_sistemas": "IT y sistemas",
        "legal": "legal",
        "fiscal": "fiscal",
        "mantenimiento": "mantenimiento",
        "seguridad": "seguridad",
        "investigacion_desarrollo": "investigación y desarrollo",
        "indeterminado": "indeterminado",
    }
    return mapping.get(domain_key, domain_key)


def _confidence_label(score: float) -> str:
    if score >= 0.75:
        return "alto"
    if score >= 0.5:
        return "medio"
    return "bajo"


def _likert_to_score(response_value: int) -> float:
    return ((response_value - 1) / 4) * 100


def _classify_maturity(score: float) -> str:
    if score < 20:
        return "Data Poor"
    if score < 40:
        return "Data Aware"
    if score < 60:
        return "Data Structured"
    if score < 80:
        return "Data Driven"
    return "Data Native"


def _maturity_message(level: str) -> str:
    messages = {
        "Data Poor": "El dato aún no está integrado en la operación diaria. Prioridad: crear hábitos básicos y visibilidad.",
        "Data Aware": "Ya existe conciencia del valor del dato. Siguiente paso: estandarizar procesos y responsabilidades.",
        "Data Structured": "La organización tiene base sólida. Siguiente paso: acelerar uso transversal para decidir más rápido.",
        "Data Driven": "El dato impulsa decisiones clave. Oportunidad: automatizar y escalar analítica avanzada.",
        "Data Native": "La cultura data-driven está plenamente integrada. Enfoque: innovación continua y ventaja competitiva.",
    }
    return messages.get(level, "Nivel no disponible")


def _get_benchmark_scores() -> pd.DataFrame:
    benchmark_data = [
        {
            "Company": "Netflix",
            "Culture": 95,
            "Access": 92,
            "Governance": 88,
            "Usage": 96,
            "Quality": 90,
            "Trust": 91,
        },
        {
            "Company": "Amazon",
            "Culture": 94,
            "Access": 93,
            "Governance": 90,
            "Usage": 95,
            "Quality": 92,
            "Trust": 90,
        },
        {
            "Company": "Google",
            "Culture": 96,
            "Access": 94,
            "Governance": 91,
            "Usage": 95,
            "Quality": 93,
            "Trust": 92,
        },
        {
            "Company": "Microsoft",
            "Culture": 93,
            "Access": 92,
            "Governance": 92,
            "Usage": 94,
            "Quality": 91,
            "Trust": 93,
        },
        {
            "Company": "Walmart",
            "Culture": 90,
            "Access": 88,
            "Governance": 89,
            "Usage": 91,
            "Quality": 90,
            "Trust": 88,
        },
    ]
    benchmark_df = pd.DataFrame(benchmark_data)
    benchmark_df["Total Score"] = benchmark_df[
        ["Culture", "Access", "Governance", "Usage", "Quality", "Trust"]
    ].mean(axis=1)
    return benchmark_df


def _compute_technical_quality_score() -> float:
    try:
        summary_df, _ = run_assessment()
    except Exception:
        return 0.0

    if summary_df.empty or "Structural Score" not in summary_df.columns:
        return 0.0

    score = float(summary_df["Structural Score"].mean())
    return max(0.0, min(100.0, score))


def _combine_survey_and_technical_scores(
    survey_dimension_scores: dict,
    technical_quality_score: float,
    survey_weight: float = 0.7,
) -> tuple[pd.DataFrame, float]:
    technical_weight = 1 - survey_weight

    dimension_mapping = {
        "data_culture": "Culture",
        "data_access": "Access",
        "data_governance": "Governance",
        "data_usage": "Usage",
        "data_quality": "Quality",
        "data_trust": "Trust",
    }

    rows = []
    for dimension_key, display_name in dimension_mapping.items():
        survey_score = float(survey_dimension_scores.get(dimension_key, 0.0))
        technical_score = float(technical_quality_score)
        combined_score = (survey_weight * survey_score) + (technical_weight * technical_score)
        rows.append(
            {
                "dimension_key": dimension_key,
                "Dimension": display_name,
                "Survey Score": survey_score,
                "Technical Score": technical_score,
                "Combined Score": combined_score,
            }
        )

    combined_df = pd.DataFrame(rows)
    combined_total_score = float(combined_df["Combined Score"].mean())
    return combined_df, combined_total_score


def _load_latest_survey_scores(csv_path: Path) -> dict | None:
    if not csv_path.exists():
        return None

    try:
        history_df = pd.read_csv(csv_path)
    except Exception:
        return None

    if history_df.empty:
        return None

    last_row = history_df.iloc[-1]
    required_columns = {
        "culture_score": "data_culture",
        "access_score": "data_access",
        "governance_score": "data_governance",
        "usage_score": "data_usage",
        "quality_score": "data_quality",
        "trust_score": "data_trust",
    }

    if not all(column in history_df.columns for column in required_columns):
        return None

    return {
        dimension_key: float(last_row[column])
        for column, dimension_key in required_columns.items()
    }


def render_maturity_survey():
    st.subheader("🧭 Data Maturity Survey")
    st.markdown(
        """
        Responde en **3-5 minutos**. No necesitas conocimiento técnico.
        Marca el grado de acuerdo en cada afirmación para estimar la madurez de datos de tu empresa.
        """
    )

    st.info(
        "Escala de respuesta: 1 = Totalmente en desacuerdo · 2 = En desacuerdo · "
        "3 = Neutral · 4 = De acuerdo · 5 = Totalmente de acuerdo"
    )

    survey_questions = {
        "data_culture": [
            "La dirección promueve decisiones basadas en datos.",
            "Los equipos consideran los datos en su trabajo diario.",
            "Existe una mentalidad de mejora continua apoyada en datos.",
            "Se fomenta compartir aprendizajes obtenidos del análisis de datos.",
        ],
        "data_access": [
            "Accedemos rápidamente a los datos que necesitamos.",
            "Las fuentes de datos relevantes están centralizadas o bien documentadas.",
            "Los permisos de acceso están claros para cada rol.",
            "Disponemos de herramientas adecuadas para consultar datos.",
        ],
        "data_governance": [
            "Existen responsables definidos para los principales datos de negocio.",
            "Hay reglas claras para nomenclatura y definición de datos.",
            "Se aplican políticas de seguridad y cumplimiento sobre los datos.",
            "Se revisa periódicamente la consistencia de los datos críticos.",
        ],
        "data_usage": [
            "Usamos dashboards o reportes de forma frecuente para decidir.",
            "Las reuniones de seguimiento incluyen indicadores basados en datos.",
            "Se realizan análisis ad-hoc para responder preguntas del negocio.",
            "El uso de datos genera acciones concretas y medibles.",
        ],
        "data_quality": [
            "Los datos presentan pocos errores para operar con confianza.",
            "Detectamos y corregimos incidencias de calidad de datos con rapidez.",
            "Controlamos valores nulos, duplicados e inconsistencias de forma regular.",
            "Las fuentes de datos mantienen formatos homogéneos y estables.",
        ],
        "data_trust": [
            "Confiamos en que los datos reflejan la realidad del negocio.",
            "Las diferentes áreas manejan cifras coherentes entre sí.",
            "Podemos explicar de dónde viene cada indicador clave.",
            "Existe transparencia sobre limitaciones o sesgos en los datos.",
        ],
    }

    dimension_labels = {
        "data_culture": "🏛️ Cultura del dato",
        "data_access": "🔎 Acceso al dato",
        "data_governance": "🧩 Gobierno del dato",
        "data_usage": "📈 Uso del dato",
        "data_quality": "✅ Calidad del dato",
        "data_trust": "🤝 Confianza en el dato",
    }

    likert_labels = {
        1: "1 · Totalmente en desacuerdo",
        2: "2 · En desacuerdo",
        3: "3 · Neutral",
        4: "4 · De acuerdo",
        5: "5 · Totalmente de acuerdo",
    }

    st.markdown("### Paso 1: Completa la encuesta")

    output_dir = Path("data")
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / "survey_results.csv"

    responses = {}

    with st.form("maturity_survey_form"):
        tabs = st.tabs([dimension_labels[d] for d in survey_questions.keys()])
        for tab, (dimension, questions) in zip(tabs, survey_questions.items()):
            with tab:
                st.caption("Selecciona una opción por pregunta")
                for index, question in enumerate(questions, start=1):
                    response_key = f"{dimension}_q{index}"
                    responses[response_key] = st.radio(
                        question,
                        options=[1, 2, 3, 4, 5],
                        index=2,
                        format_func=lambda x: likert_labels[x],
                        horizontal=True,
                        key=response_key,
                    )

        submit = st.form_submit_button("Enviar encuesta")

    survey_dimension_scores = None

    if submit:
        dimension_scores = {}
        for dimension in survey_questions:
            dimension_responses = [responses[f"{dimension}_q{i}"] for i in range(1, 5)]
            converted_scores = [_likert_to_score(value) for value in dimension_responses]
            dimension_scores[dimension] = sum(converted_scores) / len(converted_scores)

        culture_score = dimension_scores["data_culture"]
        access_score = dimension_scores["data_access"]
        governance_score = dimension_scores["data_governance"]
        usage_score = dimension_scores["data_usage"]
        quality_score = dimension_scores["data_quality"]
        trust_score = dimension_scores["data_trust"]

        maturity_score = sum([
            culture_score,
            access_score,
            governance_score,
            usage_score,
            quality_score,
            trust_score,
        ]) / 6

        maturity_level = _classify_maturity(maturity_score)

        result_row = {
            "timestamp": pd.Timestamp.now().isoformat(),
            **responses,
            "culture_score": culture_score,
            "access_score": access_score,
            "governance_score": governance_score,
            "usage_score": usage_score,
            "quality_score": quality_score,
            "trust_score": trust_score,
            "maturity_score": maturity_score,
            "maturity_level": maturity_level,
        }
        pd.DataFrame([result_row]).to_csv(
            output_path,
            mode="a",
            index=False,
            header=not output_path.exists(),
        )
        survey_dimension_scores = dimension_scores
    else:
        survey_dimension_scores = _load_latest_survey_scores(output_path)
        if survey_dimension_scores is None:
            st.info("Completa y envía la encuesta para ver el benchmark y el score combinado.")
            return
        st.caption("Mostrando último resultado de encuesta guardado en data/survey_results.csv")

    technical_quality_score = _compute_technical_quality_score()
    combined_df, combined_total_score = _combine_survey_and_technical_scores(
        survey_dimension_scores,
        technical_quality_score,
        survey_weight=0.7,
    )
    combined_maturity_level = _classify_maturity(combined_total_score)

    benchmark_df = _get_benchmark_scores()
    benchmark_mean_score = float(benchmark_df["Total Score"].mean())
    delta_vs_benchmark = combined_total_score - benchmark_mean_score

    st.markdown("### Paso 2: Resultado")

    result_col_1, result_col_2, result_col_3 = st.columns([1, 1, 1])
    with result_col_1:
        st.metric(
            "Data Driven Maturity Score (Combinado)",
            f"{combined_total_score:.1f}",
            f"{delta_vs_benchmark:+.1f} vs benchmark",
        )

    with result_col_2:
        st.metric("Benchmark líderes (media)", f"{benchmark_mean_score:.1f}")

    with result_col_3:
        st.metric("Score técnico Discovery", f"{technical_quality_score:.1f}")

    st.success(f"Nivel combinado: {combined_maturity_level}")
    st.write(_maturity_message(combined_maturity_level))

    st.caption("Ponderación aplicada: 70% encuesta · 30% técnico (Data Discovery)")

    st.markdown("#### Scores combinados por dimensión")
    st.dataframe(
        combined_df[["Dimension", "Survey Score", "Technical Score", "Combined Score"]].round(1),
        use_container_width=True,
    )

    st.markdown("### Paso 3: Comparación benchmark")

    comparison_df = pd.concat(
        [
            benchmark_df[["Company", "Total Score"]],
            pd.DataFrame([
                {
                    "Company": "PYME",
                    "Total Score": combined_total_score,
                }
            ]),
        ],
        ignore_index=True,
    )
    comparison_df["Group"] = comparison_df["Company"].apply(
        lambda company: "Empresa" if company == "PYME" else "Benchmark"
    )

    bar_fig = px.bar(
        comparison_df.sort_values("Total Score", ascending=False),
        x="Company",
        y="Total Score",
        color="Group",
        color_discrete_map={"Benchmark": "#9aa0a6", "Empresa": "#1f77b4"},
        text="Total Score",
        range_y=[0, 100],
        title="Comparativa de madurez total: PYME vs líderes data-driven",
    )
    bar_fig.update_traces(texttemplate="%{text:.1f}", textposition="outside")
    bar_fig.update_layout(
        plot_bgcolor="white",
        paper_bgcolor="white",
        font=dict(color="#1a1a1a"),
        xaxis_title="Organización",
        yaxis_title="Score total (0-100)",
        showlegend=True,
    )
    st.plotly_chart(bar_fig, use_container_width=True)

    radar_benchmark = st.selectbox(
        "Selecciona benchmark para comparar en radar",
        benchmark_df["Company"].tolist(),
        index=0,
    )

    benchmark_row = benchmark_df[benchmark_df["Company"] == radar_benchmark].iloc[0]
    radar_dimensions = combined_df["Dimension"].tolist()
    pme_radar_scores = combined_df["Combined Score"].tolist()
    benchmark_radar_scores = [
        float(benchmark_row["Culture"]),
        float(benchmark_row["Access"]),
        float(benchmark_row["Governance"]),
        float(benchmark_row["Usage"]),
        float(benchmark_row["Quality"]),
        float(benchmark_row["Trust"]),
    ]

    radar_figure = go.Figure()
    radar_figure.add_trace(
        go.Scatterpolar(
            r=pme_radar_scores + [pme_radar_scores[0]],
            theta=radar_dimensions + [radar_dimensions[0]],
            fill="toself",
            name="PYME",
        )
    )
    radar_figure.add_trace(
        go.Scatterpolar(
            r=benchmark_radar_scores + [benchmark_radar_scores[0]],
            theta=radar_dimensions + [radar_dimensions[0]],
            fill="toself",
            name=radar_benchmark,
        )
    )
    radar_figure.update_layout(
        title="Radar de madurez por dimensión (PYME vs benchmark)",
        polar=dict(radialaxis=dict(visible=True, range=[0, 100])),
        showlegend=True,
    )

    st.markdown("### Paso 4: Visualización por dimensión")
    st.plotly_chart(radar_figure, use_container_width=True)


def render_ecosystem_mode():
    raw_folder = Path("raw_data")

    if not raw_folder.exists():
        st.warning("La carpeta 'raw_data' no existe en el workspace.")
        return

    tabular_files = [
        file for file in raw_folder.iterdir()
        if file.is_file() and file.suffix.lower() in {".xlsx", ".csv"}
    ]
    if not tabular_files:
        st.info("No se encontraron archivos .xlsx o .csv dentro de 'raw_data'.")
        return

    try:
        ecosystem_data = run_ecosystem_assessment("raw_data")
    except ValueError as exc:
        st.info(str(exc))
        return
    except FileNotFoundError as exc:
        st.warning(str(exc))
        return
    except Exception as exc:
        st.error(f"Error al ejecutar el análisis de ecosistema: {exc}")
        return

    st.markdown("## 🌍 Resumen Ejecutivo del Ecosistema")
    st.write(ecosystem_data.get("ecosystem_summary", "No hay resumen disponible."))

    files_data = ecosystem_data.get("files", {})
    file_rows = []
    for file_name, summary in files_data.items():
        file_rows.append(
            {
                "Nombre archivo": file_name,
                "Dominio detectado": _map_domain_to_spanish(
                    summary.get("classification", {}).get("likely_dataset_type", "indeterminado")
                ),
                "Confianza dominio": f"{summary.get('classification', {}).get('domain_confidence_score', 0)}/100",
                "Nº filas": summary.get("structure", {}).get("total_rows", 0),
                "Nº columnas": summary.get("structure", {}).get("total_columns", 0),
            }
        )

    st.markdown("## 📁 Archivos Detectados")
    st.dataframe(pd.DataFrame(file_rows), use_container_width=True)

    cross_file = ecosystem_data.get("cross_file_analysis", {})
    fk_candidates = cross_file.get("possible_foreign_keys", [])

    st.markdown("## 🔗 Relaciones Detectadas")
    if fk_candidates:
        rel_rows = []
        for rel in fk_candidates:
            score = float(rel.get("confidence_score", 0.0))
            rel_rows.append(
                {
                    "Archivo origen": rel.get("source_file", "N/D"),
                    "Columna origen": rel.get("source_column", "N/D"),
                    "Archivo destino": rel.get("target_file", "N/D"),
                    "Tipo relación": "Posible clave foránea",
                    "Nivel de confianza": _confidence_label(score),
                }
            )
        st.dataframe(pd.DataFrame(rel_rows), use_container_width=True)
    else:
        st.info("No se detectaron relaciones interarchivo con evidencia suficiente.")

# ==========================
# INVENTARIO DE ACTIVOS
# ==========================


@st.cache_data(show_spinner=False)
def _cached_inventory(folder: str) -> pd.DataFrame:
    return build_data_asset_inventory(folder)


def render_inventory_mode():
    st.markdown("## 📦 Inventario de Activos de Datos")
    st.caption("Catalogación automática de todos los datasets del ecosistema")

    raw_folder = Path("raw_data")
    if not raw_folder.exists():
        st.warning("La carpeta 'raw_data' no existe en el workspace.")
        return

    with st.spinner("Construyendo inventario de activos de datos…"):
        try:
            inventory_df = _cached_inventory(str(raw_folder))
        except ValueError as exc:
            st.info(str(exc))
            return
        except Exception as exc:
            st.error(f"Error al construir el inventario: {exc}")
            return

    if inventory_df.empty:
        st.info("No se generaron filas de inventario.")
        return

    # ── Resumen ejecutivo ──
    summary_text = generate_inventory_summary(inventory_df)
    st.text(summary_text)

    # ── KPIs ──
    kpi1, kpi2, kpi3 = st.columns(3)
    kpi1.metric("Total datasets", len(inventory_df))
    kpi2.metric(
        "Áreas detectadas",
        inventory_df["Área"].nunique(),
    )
    avg_conf = inventory_df["Confianza"].mean()
    kpi3.metric("Confianza media", f"{avg_conf:.0f}/100")

    # ── Gráficos ──
    col_bar, col_pie = st.columns(2)

    with col_bar:
        tipo_counts = inventory_df["Tipo"].value_counts().reset_index()
        tipo_counts.columns = ["Tipo", "Cantidad"]
        fig_bar = px.bar(
            tipo_counts,
            x="Tipo",
            y="Cantidad",
            color="Tipo",
            text="Cantidad",
            title="Distribución por tipo de dato",
        )
        fig_bar.update_layout(plot_bgcolor="white", paper_bgcolor="white", showlegend=False)
        st.plotly_chart(fig_bar, use_container_width=True)

    with col_pie:
        area_counts = inventory_df["Área"].value_counts().reset_index()
        area_counts.columns = ["Área", "Cantidad"]
        fig_pie = px.pie(
            area_counts,
            names="Área",
            values="Cantidad",
            title="Distribución por área funcional",
        )
        fig_pie.update_layout(paper_bgcolor="white")
        st.plotly_chart(fig_pie, use_container_width=True)

    # ── Tabla completa ──
    st.markdown("### 📋 Inventario completo")
    st.dataframe(inventory_df, use_container_width=True)

    # ── Exportar ──
    output_path = Path("Data_Asset_Inventory.xlsx")
    if st.button("📥 Exportar inventario a Excel"):
        export_inventory_to_excel(inventory_df, output_path)
        st.success(f"Inventario exportado a {output_path}")


# ==========================
# EJECUCIÓN POR MODO
# ==========================

if analysis_mode == "Archivo individual":
    render_individual_mode()
elif analysis_mode == "Ecosistema completo":
    render_ecosystem_mode()
elif analysis_mode == "Inventario de Activos":
    render_inventory_mode()
else:
    render_maturity_survey()