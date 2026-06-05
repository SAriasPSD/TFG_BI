from __future__ import annotations

from pathlib import Path
from typing import Any, Callable
import re
import unicodedata

import pandas as pd


Identifier = str
SummaryDict = dict[str, Any]
LLMEnhancer = Callable[[str, SummaryDict], str]


ID_HINTS = ("id", "code", "key", "uuid", "ref", "number", "no")
DATE_HINTS = ("date", "time", "day", "month", "year", "period")
AMOUNT_HINTS = (
    "amount",
    "total",
    "price",
    "cost",
    "revenue",
    "income",
    "expense",
    "balance",
    "payment",
    "value",
    "qty",
    "quantity",
)
NAME_HINTS = ("name", "customer", "client", "supplier", "vendor", "employee", "product")


DOMAIN_KEYWORDS = {
	"direccion_estrategia": {
		"direccion", "dirección", "estrategia", "strategy", "strategic", "objetivo", "objetivos", "goal", "goals",
		"kpi", "okr", "bsc", "plan", "planning", "forecast", "presupuesto", "budget", "board", "management",
		"gerencia", "ceo", "scorecard", "performance", "rendimiento", "target", "meta", "metas",
	},
	"finanzas": {
		"finanzas", "finance", "financial", "cashflow", "cash_flow", "flujo_caja", "flujo", "caja", "liquidez", "liquidity",
		"tesoreria", "treasury", "rentabilidad", "profitability", "roi", "roe", "ebitda", "margin", "margen", "ratio",
		"financing", "financiacion", "financiación", "capital", "working_capital", "capital_trabajo",
	},
	"contabilidad": {
		"contabilidad", "accounting", "ledger", "libro_mayor", "mayor", "diario", "journal", "asiento", "entry", "entries",
		"debe", "haber", "debit", "credit", "balance", "trial_balance", "balance_comprobacion", "pnl", "estado_resultados",
		"cuenta", "cuentas", "account", "accounts", "coa", "chart_of_accounts", "plan_contable", "gl", "subledger", "conciliacion",
		"conciliación", "accrual", "devengo", "amortizacion", "amortización",
	},
	"tesoreria": {
		"tesoreria", "tesorería", "treasury", "bank", "banco", "banks", "banking", "payment", "payments", "cobro", "cobros",
		"pago", "pagos", "cash", "cash_position", "posicion_caja", "posición_caja", "remesa", "remittance", "transfer", "transferencia",
		"vencimiento", "due_date", "liquidez", "liquidity", "reconciliation", "bank_reconciliation", "conciliacion_bancaria",
	},
	"ventas": {
		"venta", "ventas", "sale", "sales", "invoice", "invoices", "factura", "facturas", "order", "orders", "pedido", "pedidos",
		"revenue", "ingreso", "ingresos", "pricing", "price", "precio", "precios", "quantity", "qty", "cantidad", "cantidades",
		"discount", "descuento", "descuentos", "quotation", "quote", "cotizacion", "cotización", "opportunity", "pipeline",
	},
	"compras": {
		"compra", "compras", "purchase", "purchases", "po", "purchase_order", "orden_compra", "order", "supplier_order",
		"solicitud_compra", "requisition", "procurement", "abastecimiento", "sourcing", "proveedor", "vendor", "supplier",
		"lead_time", "plazo_entrega", "recepcion", "recepción", "receipt", "cost", "costo", "coste", "negotiation", "licitacion",
		"licitación",
	},
	"gastos": {
		"gasto", "gastos", "expense", "expenses", "cost", "costs", "costo", "coste", "travel", "viaje", "viatico", "viático",
		"dieta", "allowance", "reembolso", "reimbursement", "receipt", "ticket", "invoice", "factura", "opex", "capex",
		"overhead", "indirecto", "indirect", "budget", "presupuesto", "variance", "desviacion", "desviación",
	},
	"clientes_crm": {
		"cliente", "clientes", "customer", "customers", "crm", "lead", "leads", "prospect", "prospecto", "contact", "contacto",
		"account", "cuenta", "segment", "segmento", "funnel", "pipeline", "churn", "retention", "retencion", "retención",
		"lifetime_value", "ltv", "nps", "satisfaction", "satisfaccion", "satisfacción", "opportunity", "oportunidad",
	},
	"proveedores": {
		"proveedor", "proveedores", "supplier", "suppliers", "vendor", "vendors", "partner", "tercero", "third_party",
		"vendor_id", "supplier_id", "tax_id", "vat", "cif", "nif", "payment_terms", "condiciones_pago", "rating", "evaluacion",
		"evaluación", "sla", "service_level", "on_time", "cumplimiento", "compliance", "homologacion", "homologación",
	},
	"inventario_almacen": {
		"inventario", "inventory", "stock", "sku", "item", "items", "producto", "productos", "almacen", "almacén", "warehouse",
		"location", "ubicacion", "ubicación", "batch", "lote", "serial", "serie", "on_hand", "existencias", "reorder", "reposition",
		"rotacion", "rotación", "safety_stock", "min_stock", "max_stock", "picking", "packing",
	},
	"produccion_operaciones": {
		"produccion", "producción", "production", "manufacturing", "operacion", "operación", "operations", "work_order", "orden_trabajo",
		"bom", "bill_of_materials", "routing", "route", "yield", "scrap", "merma", "cycle_time", "tiempo_ciclo", "capacity",
		"capacidad", "throughput", "oee", "linea", "línea", "planta", "shopfloor", "wip", "in_process",
	},
	"logistica": {
		"logistica", "logística", "logistics", "shipment", "shipments", "envio", "envíos", "delivery", "entrega", "dispatch",
		"transport", "transporte", "carrier", "fleet", "ruta", "route", "freight", "flete", "tracking", "tracking_number",
		"incoterm", "customs", "aduana", "last_mile", "cross_docking", "dock", "proof_of_delivery", "pod",
	},
	"recursos_humanos": {
		"rrhh", "hr", "human_resources", "recursos_humanos", "employee", "empleado", "empleados", "headcount", "plantilla",
		"recruitment", "seleccion", "selección", "hiring", "onboarding", "training", "formacion", "formación", "performance_review",
		"evaluacion", "evaluación", "talent", "competency", "competencia", "turnover", "absentismo", "absenteeism",
	},
	"nominas": {
		"nomina", "nómina", "nominas", "nóminas", "payroll", "salary", "sueldo", "wage", "gross", "net", "bruto", "neto",
		"deduction", "deduccion", "deducción", "social_security", "seguridad_social", "irpf", "tax_withholding", "retencion", "retención",
		"overtime", "horas_extra", "bonus", "bono", "benefits", "beneficios", "payslip", "liquidacion", "liquidación",
	},
	"marketing": {
		"marketing", "campaign", "campana", "campaña", "lead", "leads", "conversion", "conversión", "traffic", "trafico", "tráfico",
		"seo", "sem", "cpc", "ctr", "impression", "impresion", "impresión", "engagement", "reach", "audience", "segment",
		"segmento", "content", "contenido", "branding", "funnel", "attribution", "atribucion", "atribución",
	},
	"atencion_cliente": {
		"atencion", "atención", "customer_service", "support", "soporte", "ticket", "tickets", "case", "caso", "incident", "incidencia",
		"complaint", "queja", "reclamacion", "reclamación", "resolution", "resolucion", "resolución", "sla", "first_response",
		"csat", "nps", "helpdesk", "contact_center", "call_center", "service_desk",
	},
	"proyectos": {
		"proyecto", "proyectos", "project", "projects", "task", "tarea", "hito", "milestone", "roadmap", "cronograma", "schedule",
		"gantt", "resource", "recurso", "budget", "presupuesto", "actual", "planned", "planificado", "avance", "progress",
		"risk", "riesgo", "issue", "incidencia", "scope", "alcance", "pm", "pmo",
	},
	"activos_inmovilizado": {
		"activo", "activos", "asset", "assets", "inmovilizado", "fixed_asset", "capex", "depreciacion", "depreciación", "amortizacion",
		"amortización", "useful_life", "vida_util", "vida_útil", "book_value", "valor_contable", "alta_activo", "baja_activo",
		"serial", "asset_id", "maintenance", "mantenimiento", "lease", "arrendamiento",
	},
	"calidad_compliance": {
		"calidad", "quality", "compliance", "cumplimiento", "auditoria", "auditoría", "audit", "iso", "non_conformity", "no_conformidad",
		"control", "inspection", "inspeccion", "inspección", "traceability", "trazabilidad", "policy", "politica", "política",
		"procedure", "procedimiento", "risk_control", "control_riesgo", "kpi_calidad",
	},
	"it_sistemas": {
		"it", "ti", "sistemas", "system", "systems", "application", "aplicacion", "aplicación", "server", "servidor", "database",
		"bd", "db", "infra", "infrastructure", "network", "red", "security", "seguridad", "incident", "ticket", "helpdesk",
		"access", "acceso", "role", "rol", "user", "usuario", "backup", "restore", "integration", "api",
	},
	"legal": {
		"legal", "contract", "contrato", "contracts", "clause", "clausula", "cláusula", "litigation", "litigio", "law", "ley",
		"regulation", "regulacion", "regulación", "nda", "agreement", "acuerdo", "terms", "terminos", "términos", "liability",
		"responsabilidad", "claim", "reclamacion", "reclamación", "juridico", "jurídico",
	},
	"fiscal": {
		"fiscal", "tax", "impuesto", "impuestos", "vat", "iva", "withholding", "retencion", "retención", "corporate_tax",
		"income_tax", "irpf", "tax_base", "base_imponible", "declaracion", "declaración", "filing", "tributo", "tributacion",
		"tributación", "deductible", "deducible", "tax_id", "nif", "cif",
	},
	"mantenimiento": {
		"mantenimiento", "maintenance", "preventivo", "preventive", "correctivo", "corrective", "work_order", "orden_trabajo",
		"asset", "activo", "downtime", "paro", "uptime", "availability", "disponibilidad", "failure", "fallo", "repair", "reparacion",
		"reparación", "spare", "repuesto", "mttr", "mtbf", "intervention", "intervencion", "intervención",
	},
	"seguridad": {
		"seguridad", "safety", "hse", "ehs", "prevencion", "prevención", "risk", "riesgo", "accident", "accidente", "incident",
		"incidente", "ppe", "epi", "compliance", "cumplimiento", "inspection", "inspeccion", "inspección", "emergency", "emergencia",
		"protocol", "protocolo", "hazard", "peligro", "near_miss", "first_aid", "primeros_auxilios",
	},
	"investigacion_desarrollo": {
		"i+d", "id", "r&d", "rd", "investigacion", "investigación", "desarrollo", "development", "innovation", "innovacion",
		"innovación", "prototype", "prototipo", "experiment", "experimento", "lab", "laboratorio", "patent", "patente", "idea",
		"concept", "proof_of_concept", "poc", "test", "ensayo", "formulation", "formulacion", "formulación",
	},
}


DOMAIN_STRONG_SIGNALS = {
	"ventas": {"venta", "sales", "factura", "invoice", "pedido", "order", "precio", "revenue"},
	"compras": {"compra", "purchase", "orden_compra", "purchase_order", "proveedor", "supplier", "procurement"},
	"gastos": {"gasto", "expense", "ticket", "reembolso", "opex", "coste"},
	"clientes_crm": {"cliente", "customer", "crm", "lead", "pipeline", "contacto"},
	"proveedores": {"proveedor", "supplier", "vendor", "vendor_id", "supplier_id", "homologacion"},
	"contabilidad": {"contabilidad", "accounting", "debe", "haber", "ledger", "asiento", "cuenta"},
	"tesoreria": {"tesoreria", "treasury", "banco", "bank", "cobro", "pago", "cash_position"},
	"finanzas": {"finanzas", "finance", "ebitda", "roi", "roe", "rentabilidad", "capital"},
	"inventario_almacen": {"inventario", "inventory", "stock", "almacen", "warehouse", "sku"},
	"produccion_operaciones": {"produccion", "production", "work_order", "oee", "capacidad", "throughput"},
	"logistica": {"logistica", "logistics", "envio", "shipment", "transporte", "delivery"},
	"recursos_humanos": {"rrhh", "hr", "empleado", "employee", "puesto", "cargo", "departamento", "estructura_salarial"},
	"nominas": {"nomina", "payroll", "salario", "sueldo", "salario_base", "seguridad_social", "irpf"},
	"marketing": {"marketing", "campaign", "seo", "sem", "lead", "conversion"},
	"atencion_cliente": {"atencion", "support", "ticket", "incidencia", "csat", "nps"},
	"proyectos": {"proyecto", "project", "tarea", "milestone", "presupuesto", "gantt"},
	"activos_inmovilizado": {"activo", "asset", "inmovilizado", "depreciacion", "amortizacion", "book_value"},
	"calidad_compliance": {"calidad", "quality", "compliance", "auditoria", "iso", "trazabilidad"},
	"it_sistemas": {"it", "sistemas", "server", "database", "api", "backup", "integration"},
	"legal": {"legal", "contrato", "contract", "clausula", "litigio", "regulacion"},
	"fiscal": {"fiscal", "tax", "impuesto", "iva", "vat", "declaracion", "retencion"},
	"mantenimiento": {"mantenimiento", "maintenance", "preventivo", "correctivo", "mttr", "mtbf"},
	"seguridad": {"seguridad", "safety", "hse", "accidente", "incidente", "emergencia"},
	"investigacion_desarrollo": {"r_d", "investigacion", "desarrollo", "innovation", "prototype", "poc"},
	"direccion_estrategia": {"estrategia", "strategy", "kpi", "okr", "presupuesto", "forecast", "meta"},
}


def _build_structured_domain_config() -> dict[str, dict[str, set[str]]]:
	structured: dict[str, dict[str, set[str]]] = {}
	for domain, keywords in DOMAIN_KEYWORDS.items():
		strong = DOMAIN_STRONG_SIGNALS.get(domain, set())
		supporting = set(keywords) - set(strong)
		structured[domain] = {
			"strong_signals": set(strong),
			"supporting_signals": set(supporting),
		}
	return structured


SME_FUNCTIONAL_DOMAINS = _build_structured_domain_config()


SEMANTIC_COMBINATION_RULES = [
	{"domain": "gastos", "terms": {"proveedor", "importe", "fecha"}},
	{"domain": "ventas", "terms": {"cliente", "factura", "precio"}},
	{"domain": "nominas", "terms": {"empleado", "salario"}},
	{"domain": "recursos_humanos", "terms": {"puesto", "salario"}},
	{"domain": "contabilidad", "terms": {"cuenta", "debe", "haber"}},
	{"domain": "inventario_almacen", "terms": {"stock", "almacen"}},
	{"domain": "proyectos", "terms": {"proyecto", "presupuesto"}},
]


def _safe_sheet_name(sheet_name: Any) -> str:
    return str(sheet_name).strip() if sheet_name is not None else "UnknownSheet"


def _normalize_col_name(col_name: Any) -> str:
    return re.sub(r"\s+", " ", str(col_name).strip().lower())


def _strip_accents(value: str) -> str:
	return "".join(
		char for char in unicodedata.normalize("NFD", value)
		if unicodedata.category(char) != "Mn"
	)


def _to_json_type(dtype: Any) -> str:
    return str(dtype)


def _null_percentage(series: pd.Series) -> float:
    return round(float(series.isna().mean() * 100), 2)


def _series_unique_count(series: pd.Series) -> int:
    return int(series.nunique(dropna=True))


def _is_probable_id(series: pd.Series) -> bool:
    non_null = series.dropna()
    if non_null.empty:
        return False

    unique_ratio = non_null.nunique(dropna=True) / len(non_null)
    if unique_ratio < 0.85:
        return False

    text_values = non_null.astype(str)
    avg_len = text_values.str.len().mean()
    return bool(avg_len <= 30)


def _is_probable_name(series: pd.Series) -> bool:
    if pd.api.types.is_numeric_dtype(series) or pd.api.types.is_datetime64_any_dtype(series):
        return False
    non_null = series.dropna()
    if non_null.empty:
        return False
    return bool(non_null.astype(str).str.contains(r"[A-Za-zÀ-ÿ]", regex=True).mean() > 0.7)


# 🔥 CORREGIDO AQUÍ
def _detect_date_column(series: pd.Series, sample_size: int = 2000) -> bool:
    if pd.api.types.is_datetime64_any_dtype(series):
        return True

    non_null = series.dropna()
    if non_null.empty:
        return False

    sample = non_null.astype(str).head(sample_size)

    # Eliminado infer_datetime_format (deprecated)
    parsed = pd.to_datetime(sample, errors="coerce")

    return bool(parsed.notna().mean() >= 0.7)


def _detect_financial_metric(series: pd.Series) -> bool:
    if not pd.api.types.is_numeric_dtype(series):
        return False

    non_null = series.dropna()
    if non_null.empty:
        return False

    unique_count = non_null.nunique(dropna=True)
    if unique_count <= 3:
        return False

    proportion_non_integer = (
        (non_null % 1 != 0).mean()
        if pd.api.types.is_float_dtype(non_null)
        else 0.0
    )

    return bool(proportion_non_integer > 0.1 or non_null.abs().max() > 1000)


def _count_entity_types(entity_columns: dict[str, list[str]]) -> dict[str, int]:
	counts = {"id": 0, "date": 0, "amount": 0, "name": 0}
	for tags in entity_columns.values():
		for tag in tags:
			if tag in counts:
				counts[tag] += 1
	return counts


def _detect_sequential_pattern(series: pd.Series, min_points: int = 5) -> bool:
	non_null = series.dropna()
	if len(non_null) < min_points:
		return False

	numeric = pd.to_numeric(non_null, errors="coerce")
	if numeric.notna().sum() >= min_points:
		values = numeric.dropna().astype(float).head(20).tolist()
		if len(values) >= min_points:
			diffs = [values[i + 1] - values[i] for i in range(len(values) - 1)]
			if sum(abs(d - 1) < 1e-9 for d in diffs) >= max(3, len(diffs) - 1):
				return True

	extracted = (
		non_null.astype(str)
		.str.extract(r"(\d+)", expand=False)
		.pipe(pd.to_numeric, errors="coerce")
		.dropna()
		.head(20)
	)
	if len(extracted) < min_points:
		return False

	values = extracted.astype(float).tolist()
	diffs = [values[i + 1] - values[i] for i in range(len(values) - 1)]
	return sum(abs(d - 1) < 1e-9 for d in diffs) >= max(3, len(diffs) - 1)


def _detect_recurring_patterns(
	sample_df: pd.DataFrame,
	entity_columns: dict[str, list[str]],
) -> list[str]:
	patterns: list[str] = []
	if sample_df.empty:
		return patterns

	for col, tags in entity_columns.items():
		if col not in sample_df.columns:
			continue
		series = sample_df[col]
		non_null = series.dropna()
		if non_null.empty:
			continue

		if "name" in tags:
			top_counts = non_null.astype(str).value_counts(dropna=True)
			if not top_counts.empty and int(top_counts.iloc[0]) >= 3:
				patterns.append(
					f"Valores repetidos detectados en '{col}' (el valor más frecuente aparece {int(top_counts.iloc[0])} veces en la muestra)"
				)

		if "id" in tags and _detect_sequential_pattern(non_null):
			patterns.append(f"Posible patrón secuencial de identificador en '{col}'")

	if not patterns:
		patterns.append("No se detectaron patrones recurrentes sólidos en las primeras 20 filas")

	return patterns


def _primary_key_candidates(df: pd.DataFrame, entity_columns: dict[str, list[str]]) -> list[str]:
	candidates: list[str] = []
	rows = max(len(df), 1)

	for col in df.columns:
		series = df[col]
		null_pct = series.isna().mean() * 100
		unique_ratio = series.nunique(dropna=True) / rows

		name_boost = col in entity_columns and "id" in entity_columns[col]
		if unique_ratio >= 0.98 and null_pct <= 1 and (name_boost or _is_probable_id(series)):
			candidates.append(str(col))

	return candidates


def _estimate_sheet_type(sheet_summary: SummaryDict) -> str:
	rows = sheet_summary["rows"]
	cols = sheet_summary["columns"]
	date_count = len(sheet_summary["date_columns"])
	amount_count = len(sheet_summary["financial_metric_columns"])
	dominant = sheet_summary["dominant_entity_types"]

	unique_ratios = []
	safe_rows = max(rows, 1)
	for info in sheet_summary["column_profiles"].values():
		unique_ratios.append(info["unique_values"] / safe_rows)
	avg_unique_ratio = sum(unique_ratios) / max(len(unique_ratios), 1)

	if rows <= 200 and cols <= 8 and date_count == 0 and amount_count == 0 and avg_unique_ratio < 0.45:
		return "configuration table"
	if rows <= 500 and amount_count == 0 and avg_unique_ratio < 0.35:
		return "reference table"
	if date_count > 0 and (amount_count > 0 or rows > 500):
		return "transactional data"
	if dominant["id"] > 0 and dominant["name"] > 0 and avg_unique_ratio < 0.5:
		return "master data"
	if amount_count > 0 and rows > 300:
		return "transactional data"
	return "master data"


def _normalize_keyword(keyword: str) -> str:
	normalized = _strip_accents(_normalize_col_name(keyword))
	normalized = re.sub(r"[^a-z0-9]+", "_", normalized)
	return normalized.strip("_")


def _build_normalized_functional_domains() -> dict[str, dict[str, set[str]]]:
	return {
		domain: {
			"strong_signals": {
				_normalize_keyword(keyword)
				for keyword in config["strong_signals"]
				if _normalize_keyword(keyword)
			},
			"supporting_signals": {
				_normalize_keyword(keyword)
				for keyword in config["supporting_signals"]
				if _normalize_keyword(keyword)
			},
		}
		for domain, config in SME_FUNCTIONAL_DOMAINS.items()
	}


NORMALIZED_FUNCTIONAL_DOMAINS = _build_normalized_functional_domains()

HR_STRONG_KEYWORDS = {
	"puesto",
	"cargo",
	"categoria",
	"nivel",
	"salario",
	"sueldo",
	"banda",
	"empleado",
	"departamento",
	"salario_base",
	"estructura_salarial",
}
HR_CORE_SALARY_TERMS = {"salario", "sueldo", "salario_base"}
HR_CONTEXT_TERMS = {"puesto", "empleado", "categoria", "departamento"}


def calculate_domain_confidence(votes: dict) -> dict:
	if not votes:
		return {
			"dominant_domain": "indeterminado",
			"confidence_score": 0,
			"all_domain_scores": {},
		}

	total_votes = sum(max(0, int(v)) for v in votes.values())
	if total_votes == 0:
		return {
			"dominant_domain": "indeterminado",
			"confidence_score": 0,
			"all_domain_scores": {k: 0 for k in votes},
		}

	dominant_domain = max(votes, key=votes.get)
	sorted_scores = sorted(votes.values(), reverse=True)
	dominant_score = sorted_scores[0]
	second_score = sorted_scores[1] if len(sorted_scores) > 1 else 0

	dominant_share = (dominant_score / total_votes) * 100
	margin_ratio = (dominant_score - second_score) / max(dominant_score, 1)
	confidence_score = int(round(min(100, dominant_share * 0.7 + margin_ratio * 30)))
	all_domain_scores = {domain: int(round((score / total_votes) * 100)) for domain, score in votes.items()}

	return {
		"dominant_domain": dominant_domain,
		"confidence_score": confidence_score,
		"all_domain_scores": all_domain_scores,
	}


def _classify_dataset_type(all_column_names: list[str]) -> dict[str, Any]:
	votes = {domain: 0 for domain in SME_FUNCTIONAL_DOMAINS}
	keyword_hits: dict[str, dict[str, int]] = {domain: {} for domain in SME_FUNCTIONAL_DOMAINS}
	hr_detected_terms: set[str] = set()
	observed_tokens: set[str] = set()
	triggered_semantic_rules: list[dict[str, Any]] = []

	for col_name in all_column_names:
		normalized_col = _normalize_identifier_name(str(col_name))
		if not normalized_col:
			continue
		tokens = set(normalized_col.split("_"))
		observed_tokens.update(tokens)
		observed_tokens.add(normalized_col)

		hr_matches = tokens.intersection(HR_STRONG_KEYWORDS)
		if normalized_col in HR_STRONG_KEYWORDS:
			hr_matches.add(normalized_col)
		if normalized_col.endswith("salario_base") or normalized_col == "salario_base":
			hr_matches.add("salario_base")
		if hr_matches:
			hr_detected_terms.update(hr_matches)
			for term in hr_matches:
				keyword_hits["recursos_humanos"][term] = keyword_hits["recursos_humanos"].get(term, 0) + 1

		for domain, config in NORMALIZED_FUNCTIONAL_DOMAINS.items():
			strong_signals = config["strong_signals"]
			supporting_signals = config["supporting_signals"]

			strong_matches = tokens.intersection(strong_signals)
			supporting_matches = tokens.intersection(supporting_signals)

			if normalized_col in strong_signals:
				strong_matches.add(normalized_col)
			if normalized_col in supporting_signals:
				supporting_matches.add(normalized_col)

			if strong_matches:
				votes[domain] += 20 * len(strong_matches)
				for token in strong_matches:
					keyword_hits[domain][token] = keyword_hits[domain].get(token, 0) + 2

			if supporting_matches:
				votes[domain] += 10 * len(supporting_matches)
				for token in supporting_matches:
					keyword_hits[domain][token] = keyword_hits[domain].get(token, 0) + 1

	for domain, hits in keyword_hits.items():
		strong_hit_count = 0
		normalized_strong = NORMALIZED_FUNCTIONAL_DOMAINS[domain]["strong_signals"]
		for term in hits:
			if term in normalized_strong:
				strong_hit_count += 1
		if strong_hit_count >= 2:
			votes[domain] += 15

	for rule in SEMANTIC_COMBINATION_RULES:
		domain = rule["domain"]
		rule_terms = {_normalize_keyword(term) for term in rule["terms"]}
		if rule_terms.issubset(observed_tokens):
			votes[domain] += 30
			triggered_semantic_rules.append(
				{"domain": domain, "terms": sorted(rule_terms), "bonus": 30}
			)
			for term in rule_terms:
				keyword_hits[domain][term] = keyword_hits[domain].get(term, 0) + 2

	hr_force_candidate = len(hr_detected_terms) >= 2
	if hr_force_candidate:
		high_value_terms = [term for term in hr_detected_terms if term in HR_STRONG_KEYWORDS]
		votes["recursos_humanos"] += 25 * len(high_value_terms)

	has_salary_term = any(term in hr_detected_terms for term in HR_CORE_SALARY_TERMS)
	has_hr_context = any(term in hr_detected_terms for term in HR_CONTEXT_TERMS)
	hr_salary_structure_rule = has_salary_term and has_hr_context
	if hr_salary_structure_rule:
		votes["recursos_humanos"] += 120

	confidence = calculate_domain_confidence(votes)
	dominant_domain = confidence["dominant_domain"]
	confidence_score = confidence["confidence_score"]

	if hr_force_candidate:
		dominant_domain = "recursos_humanos"
		confidence_score = max(confidence_score, 55)

	if hr_salary_structure_rule:
		dominant_domain = "recursos_humanos"
		confidence_score = max(confidence_score, 70)

	if confidence_score < 20 and dominant_domain != "recursos_humanos":
		dominant_domain = "indeterminado"

	sorted_keywords = sorted(
		keyword_hits.get(dominant_domain, {}).items(),
		key=lambda item: item[1],
		reverse=True,
	)
	top_keywords = [keyword for keyword, _ in sorted_keywords[:6]]

	return {
		"dominant_domain": dominant_domain,
		"votes": votes,
		"confidence_score": confidence_score if dominant_domain != "indeterminado" else 0,
		"all_domain_scores": confidence["all_domain_scores"],
		"top_keywords": top_keywords,
		"rule_signals": {
			"hr_detected_terms": sorted(hr_detected_terms),
			"hr_force_candidate": hr_force_candidate,
			"hr_salary_structure_rule": hr_salary_structure_rule,
			"semantic_rules_triggered": triggered_semantic_rules,
		},
	}


def _sheet_domain_hint(column_names: list[str]) -> str:
	classification = _classify_dataset_type(column_names)
	return classification["dominant_domain"]


def _modeling_approach_for_sheet(sheet_type: str) -> str:
	if sheet_type == "transactional data":
		return "control operativo con trazabilidad de eventos y métricas por periodo"
	if sheet_type == "master data":
		return "gobierno de entidades maestras y consistencia de identificadores"
	if sheet_type == "reference table":
		return "estandarización de catálogos, códigos y nomenclaturas"
	return "control de parámetros con reglas de validación explícitas"


def _sheet_type_label_es(sheet_type: str) -> str:
	mapping = {
		"transactional data": "datos transaccionales",
		"master data": "datos maestros",
		"reference table": "tabla de referencia",
		"configuration table": "tabla de configuración",
	}
	return mapping.get(sheet_type, sheet_type)


def _domain_label_es(domain: str) -> str:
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
	return mapping.get(domain, domain.replace("_", " "))


def _normalize_identifier_name(name: str) -> str:
	normalized = _strip_accents(_normalize_col_name(name))
	normalized = re.sub(r"[^a-z0-9]+", "_", normalized)
	normalized = normalized.strip("_")
	return normalized


def _confidence_level_es(confidence_score: int) -> str:
	if confidence_score > 75:
		return "alto"
	if confidence_score >= 50:
		return "medio"
	return "bajo"


def _tokenize_column_name(name: str) -> set[str]:
	normalized = _normalize_identifier_name(name)
	if not normalized:
		return set()
	return {tok for tok in normalized.split("_") if tok}


def _column_base_token(name: str) -> str:
	normalized = _normalize_identifier_name(name)
	if normalized.endswith("_id"):
		return normalized[:-3]
	if normalized.startswith("id_"):
		return normalized[3:]
	if normalized == "id":
		return "id"
	return normalized


def _safe_ratio(numerator: float, denominator: float) -> float:
	if denominator == 0:
		return 0.0
	return numerator / denominator


def _apply_hr_structural_override(
	sheet_summary: SummaryDict,
	domain_classification: dict[str, Any],
) -> dict[str, Any]:
	column_names = [_normalize_identifier_name(col) for col in sheet_summary.get("column_names", [])]
	rows = int(sheet_summary.get("rows", 0))

	has_salary_column = any(
		("salario" in col) or ("sueldo" in col) or ("salario_base" in col)
		for col in column_names
	)

	id_like_candidates = [
		col for col in column_names
		if ("puesto" in col and "id" in col)
		or ("cargo" in col and "id" in col)
		or ("categoria" in col and "id" in col)
	]

	rows_safe = max(rows, 1)
	high_unique_id_like = False
	for original_col, info in sheet_summary.get("column_profiles", {}).items():
		norm_col = _normalize_identifier_name(original_col)
		if norm_col in id_like_candidates:
			unique_ratio = _safe_ratio(float(info.get("unique_values", 0)), float(rows_safe))
			if unique_ratio >= 0.85:
				high_unique_id_like = True
				break

	descriptive_fields = 0
	for info in sheet_summary.get("column_profiles", {}).values():
		dtype = str(info.get("dtype", "")).lower()
		if "object" in dtype or "string" in dtype:
			descriptive_fields += 1

	structural_hr_pattern = bool(
		rows < 100
		and has_salary_column
		and high_unique_id_like
		and descriptive_fields >= 2
	)

	if structural_hr_pattern:
		domain_classification["dominant_domain"] = "recursos_humanos"
		domain_classification["confidence_score"] = max(int(domain_classification.get("confidence_score", 0)), 70)
		domain_classification["top_keywords"] = sorted(
			set(domain_classification.get("top_keywords", []) + ["puesto", "salario", "empleado", "departamento"])
		)[:6]
		rule_signals = domain_classification.get("rule_signals", {})
		rule_signals["hr_structural_masterdata_rule"] = True
		domain_classification["rule_signals"] = rule_signals
		sheet_summary["estimated_sheet_type"] = "master data"

	return domain_classification


# ⚠️ El resto del script permanece EXACTAMENTE igual
# (No lo repito para no hacer el mensaje innecesariamente largo)

def _column_entity_tags(column_name: str, series: pd.Series) -> list[str]:
	normalized = _normalize_col_name(column_name)
	tags: list[str] = []

	if any(hint in normalized for hint in ID_HINTS) or _is_probable_id(series):
		tags.append("id")
	if any(hint in normalized for hint in DATE_HINTS) or _detect_date_column(series):
		tags.append("date")
	if any(hint in normalized for hint in AMOUNT_HINTS) or _detect_financial_metric(series):
		tags.append("amount")
	if any(hint in normalized for hint in NAME_HINTS) or _is_probable_name(series):
		tags.append("name")

	return sorted(set(tags))


def profile_sheet(df: pd.DataFrame, sheet_name: str) -> SummaryDict:
	column_profiles: dict[str, SummaryDict] = {}
	entity_columns: dict[str, list[str]] = {}
	date_columns: list[str] = []
	financial_metric_columns: list[str] = []

	for col in df.columns:
		series = df[col]
		col_profile = {
			"dtype": _to_json_type(series.dtype),
			"null_percentage": _null_percentage(series),
			"unique_values": _series_unique_count(series),
		}
		column_profiles[str(col)] = col_profile

		tags = _column_entity_tags(str(col), series)
		if tags:
			entity_columns[str(col)] = tags
		if "date" in tags:
			date_columns.append(str(col))
		if "amount" in tags and pd.api.types.is_numeric_dtype(series):
			financial_metric_columns.append(str(col))

	duplicate_rows = int(df.duplicated().sum())

	dominant_entity_types = _count_entity_types(entity_columns)
	sample_df = df.head(20)
	recurring_patterns = _detect_recurring_patterns(sample_df, entity_columns)
	pk_candidates = _primary_key_candidates(df, entity_columns)

	sheet_summary = {
		"sheet_name": _safe_sheet_name(sheet_name),
		"rows": int(df.shape[0]),
		"columns": int(df.shape[1]),
		"sample_rows_analyzed": int(min(20, len(df))),
		"column_names": [str(c) for c in df.columns],
		"column_profiles": column_profiles,
		"duplicated_rows": duplicate_rows,
		"entity_columns": entity_columns,
		"dominant_entity_types": dominant_entity_types,
		"recurring_patterns": recurring_patterns,
		"primary_key_candidates": pk_candidates,
		"date_columns": sorted(set(date_columns)),
		"financial_metric_columns": sorted(set(financial_metric_columns)),
	}

	sheet_summary["estimated_sheet_type"] = _estimate_sheet_type(sheet_summary)
	domain_classification = _classify_dataset_type(sheet_summary["column_names"])
	domain_classification = _apply_hr_structural_override(sheet_summary, domain_classification)
	sheet_summary["domain_hint"] = domain_classification["dominant_domain"]
	sheet_summary["domain_confidence_score"] = domain_classification["confidence_score"]
	sheet_summary["domain_confidence_level"] = _confidence_level_es(domain_classification["confidence_score"])
	sheet_summary["domain_top_keywords"] = domain_classification["top_keywords"]
	sheet_summary["domain_rule_signals"] = domain_classification.get("rule_signals", {})

	return sheet_summary


def generate_sheet_content_summary(sheet_summary: dict) -> str:
	sheet_name = sheet_summary.get("sheet_name", "UnknownSheet")
	sheet_type = sheet_summary.get("estimated_sheet_type", "master data")
	domain_hint = sheet_summary.get("domain_hint", "indeterminado")
	sheet_type_es = _sheet_type_label_es(sheet_type)
	domain_hint_es = _domain_label_es(domain_hint)
	domain_confidence_score = int(sheet_summary.get("domain_confidence_score", 0))
	domain_confidence_level = sheet_summary.get("domain_confidence_level", _confidence_level_es(domain_confidence_score))
	domain_keywords = sheet_summary.get("domain_top_keywords", [])
	domain_signals = sheet_summary.get("domain_rule_signals", {})
	rows = sheet_summary.get("rows", 0)
	columns = sheet_summary.get("columns", 0)
	dominant = sheet_summary.get("dominant_entity_types", {"id": 0, "date": 0, "amount": 0, "name": 0})
	pk_candidates = sheet_summary.get("primary_key_candidates", [])
	patterns = sheet_summary.get("recurring_patterns", [])

	if sheet_type == "transactional data":
		entity_description = "registros a nivel de evento como movimientos, operaciones o transacciones"
		business_use = "seguimiento operativo, monitoreo de KPI y análisis temporal"
	elif sheet_type == "master data":
		entity_description = "entidades maestras del negocio mantenidas en el tiempo"
		business_use = "estandarización de entidades, segmentación y control de consistencia"
	elif sheet_type == "reference table":
		entity_description = "valores de clasificación o entidades de referencia"
		business_use = "armonización de códigos y uniones controladas entre conjuntos"
	else:
		entity_description = "parámetros operativos o reglas de configuración"
		business_use = "transformaciones gobernadas por reglas y controles de consistencia"

	modeling_approach = _modeling_approach_for_sheet(sheet_type)
	pk_text = ", ".join(pk_candidates[:3]) if pk_candidates else "sin un candidato sólido de clave primaria unicolumna"
	pattern_text = "; ".join(patterns[:2])
	domain_keywords_text = ", ".join(domain_keywords[:5]) if domain_keywords else "sin palabras clave concluyentes"
	structural_pattern_text = "no"
	if domain_signals.get("hr_structural_masterdata_rule"):
		structural_pattern_text = "sí"

	if domain_hint == "recursos_humanos":
		context_sentence = "Esta hoja contiene información de Recursos Humanos relacionada con la estructura de puestos y salarios."
	else:
		context_sentence = f"La hoja '{sheet_name}' probablemente contiene {sheet_type_es} en un contexto {domain_hint_es}, con {rows} filas y {columns} columnas."

	return (
		f"{context_sentence} "
		f"El área funcional detectada presenta una confianza {domain_confidence_level} ({domain_confidence_score}/100), respaldada por términos como {domain_keywords_text}. "
		f"Patrón estructural relevante detectado: {structural_pattern_text}. Tipo de entidad inferido: {entity_description}. "
		f"La estructura detectada está dominada por identificadores ({dominant.get('id', 0)}), fechas ({dominant.get('date', 0)}), "
		f"importes ({dominant.get('amount', 0)}) y campos nominales ({dominant.get('name', 0)}). "
		f"Este patrón sugiere que la hoja se utiliza para {business_use} y representa {entity_description}. "
		f"Señales de patrón: {pattern_text}. Candidatos de clave primaria: {pk_text}. "
		f"Foco recomendado de discovery: {modeling_approach}."
	)


def generate_workbook_content_summary(sheet_summaries: list[dict]) -> str:
	if not sheet_summaries:
		return "El libro no contiene hojas analizables."

	type_counts = {
		"transactional data": 0,
		"master data": 0,
		"reference table": 0,
		"configuration table": 0,
	}
	domain_counts: dict[str, int] = {}
	total_rows = 0
	total_cols = 0

	for sheet in sheet_summaries:
		sheet_type = sheet.get("estimated_sheet_type", "master data")
		type_counts[sheet_type] = type_counts.get(sheet_type, 0) + 1
		domain = sheet.get("domain_hint", "indeterminado")
		domain_counts[domain] = domain_counts.get(domain, 0) + 1
		total_rows += int(sheet.get("rows", 0))
		total_cols += int(sheet.get("columns", 0))

	primary_type = max(type_counts, key=type_counts.get)
	primary_domain = max(domain_counts, key=domain_counts.get)
	primary_type_es = _sheet_type_label_es(primary_type)
	primary_domain_es = _domain_label_es(primary_domain)
	avg_domain_confidence = int(round(sum(int(s.get("domain_confidence_score", 0)) for s in sheet_summaries) / max(len(sheet_summaries), 1)))
	domain_conf_level = _confidence_level_es(avg_domain_confidence)
	discovery_approach = "diagnóstico transversal con foco en calidad estructural, gobernanza e integración"
	if primary_type == "transactional data":
		discovery_approach = "lectura operativa de eventos, control temporal y estabilidad de identificadores"
	elif primary_type == "master data":
		discovery_approach = "gobierno de entidades maestras, unicidad y estandarización nominal"

	return (
		f"Este libro parece representar un conjunto de datos de ámbito {primary_domain_es}, compuesto principalmente por {primary_type_es}. "
		f"La clasificación funcional global presenta una confianza {domain_conf_level} ({avg_domain_confidence}/100). "
		f"En {len(sheet_summaries)} hoja(s) acumula {total_rows} filas y {total_cols} columnas (suma por hoja). "
		f"La información puede habilitar casos de uso de BI como monitoreo, segmentación y análisis transversal de procesos cuando se integre de forma consistente. "
		f"El enfoque recomendado de discovery es {discovery_approach}, con justificación explícita basada en señales estructurales."
	)


def _classify_data_model(total_rows: int, avg_unique_ratio: float, date_columns_count: int) -> str:
	if total_rows >= 1000 and (date_columns_count > 0 or avg_unique_ratio > 0.25):
		return "transactional"
	if avg_unique_ratio < 0.2:
		return "master_data"
	return "mixed"


def _aggregate_quality(sheet_summaries: list[SummaryDict]) -> SummaryDict:
	total_rows = sum(s["rows"] for s in sheet_summaries)
	total_duplicates = sum(s["duplicated_rows"] for s in sheet_summaries)

	null_stats: dict[str, float] = {}
	high_null_columns: list[Identifier] = []

	for sheet in sheet_summaries:
		sheet_name = sheet["sheet_name"]
		for col, info in sheet["column_profiles"].items():
			key = f"{sheet_name}.{col}"
			null_stats[key] = info["null_percentage"]
			if info["null_percentage"] >= 40:
				high_null_columns.append(key)

	avg_null_pct = round(sum(null_stats.values()) / max(len(null_stats), 1), 2)
	duplicate_pct = round((total_duplicates / max(total_rows, 1)) * 100, 2)

	risk_flags = []
	if avg_null_pct >= 20:
		risk_flags.append("high_missingness")
	if duplicate_pct >= 5:
		risk_flags.append("high_duplicates")
	if len(high_null_columns) >= 3:
		risk_flags.append("multiple_sparse_columns")

	return {
		"average_null_percentage": avg_null_pct,
		"duplicate_rows": total_duplicates,
		"duplicate_rows_percentage": duplicate_pct,
		"high_null_columns": high_null_columns,
		"risk_flags": risk_flags,
	}


def _generate_executive_summary(
	structure: SummaryDict,
	quality: SummaryDict,
	classification: SummaryDict,
) -> str:
	rows = structure["total_rows"]
	cols = structure["total_columns"]
	sheets = structure["total_sheets"]
	dataset_type = classification["likely_dataset_type"]
	dataset_type_label = _domain_label_es(dataset_type)
	domain_confidence_score = int(classification.get("domain_confidence_score", 0))
	domain_confidence_level = classification.get("domain_confidence_level", _confidence_level_es(domain_confidence_score))
	domain_keywords = classification.get("top_detected_keywords", [])
	domain_keywords_text = ", ".join(domain_keywords[:5]) if domain_keywords else "sin palabras clave concluyentes"
	model_type = classification["data_model"]

	risks = []
	if quality["average_null_percentage"] >= 20:
		risks.append("valores nulos elevados en columnas relevantes")
	if quality["duplicate_rows_percentage"] >= 5:
		risks.append("nivel material de registros duplicados")
	if quality["high_null_columns"]:
		risks.append("dispersión estructural en múltiples campos")
	if not risks:
		risks.append("sin patrones críticos de calidad en una primera revisión")

	weaknesses = []
	if sheets > 1:
		weaknesses.append("posible fragmentación de información entre hojas")
	if classification["date_columns_count"] == 0:
		weaknesses.append("ausencia de campos de fecha explícitos para análisis temporal")
	if classification["financial_metric_columns_count"] == 0:
		weaknesses.append("escasez de indicadores financieros numéricos explícitos")
	if not weaknesses:
		weaknesses.append("estructura razonablemente apta para explotación analítica estándar")

	return (
		f"El libro contiene {sheets} hoja(s), {rows} filas y {cols} columnas en total. "
		f"Según las señales estructurales, probablemente corresponde al área funcional {dataset_type_label} con confianza {domain_confidence_level} ({domain_confidence_score}/100), "
		f"apoyada por términos como {domain_keywords_text}. Su comportamiento principal es {model_type}. "
		f"Los principales riesgos de calidad identificados son: {', '.join(risks)}. "
		f"Las debilidades estructurales más relevantes son: {', '.join(weaknesses)}."
	)


def _generate_technical_summary(
	structure: SummaryDict,
	quality: SummaryDict,
	classification: SummaryDict,
) -> str:
	return (
		f"Hojas analizadas: {structure['total_sheets']}. "
		f"Filas globales: {structure['total_rows']}, columnas globales (suma por hoja): {structure['total_columns']}. "
		f"Porcentaje medio de nulos: {quality['average_null_percentage']}%. "
		f"Filas duplicadas: {quality['duplicate_rows']} ({quality['duplicate_rows_percentage']}%). "
		f"Columnas de fecha detectadas: {classification['date_columns_count']}; "
		f"columnas financieras detectadas: {classification['financial_metric_columns_count']}; "
		f"clasificación del comportamiento estructural: {classification['data_model']}; "
		f"clasificación de dominio: {_domain_label_es(classification['likely_dataset_type'])}; "
		f"confianza de dominio: {classification.get('domain_confidence_score', 0)}/100."
	)


def _collect_cross_file_column_stats(file_summaries: dict[str, SummaryDict]) -> list[dict[str, Any]]:
	registry: list[dict[str, Any]] = []

	for file_name, summary in file_summaries.items():
		sheets = summary.get("structure", {}).get("sheets", [])
		for sheet in sheets:
			sheet_name = sheet.get("sheet_name", "UnknownSheet")
			rows = max(int(sheet.get("rows", 0)), 1)
			entity_columns = sheet.get("entity_columns", {})
			for col_name, profile in sheet.get("column_profiles", {}).items():
				normalized_col = _normalize_identifier_name(col_name)
				tags = entity_columns.get(col_name, [])
				unique_ratio = _safe_ratio(float(profile.get("unique_values", 0)), float(rows))
				registry.append(
					{
						"file": file_name,
						"sheet": sheet_name,
						"column": col_name,
						"normalized_column": normalized_col,
						"tags": tags,
						"unique_ratio": round(unique_ratio, 4),
						"sheet_type": sheet.get("estimated_sheet_type", "master data"),
					}
				)

	return registry


def detect_cross_file_relationships(file_summaries: dict) -> dict:
	column_registry = _collect_cross_file_column_stats(file_summaries)

	shared_columns: list[dict[str, Any]] = []
	possible_foreign_keys: list[dict[str, Any]] = []

	by_normalized: dict[str, list[dict[str, Any]]] = {}
	for item in column_registry:
		by_normalized.setdefault(item["normalized_column"], []).append(item)

	for norm_name, cols in by_normalized.items():
		files_involved = sorted({c["file"] for c in cols})
		if len(files_involved) >= 2:
			mean_ratio = sum(c["unique_ratio"] for c in cols) / len(cols)
			variation = max(c["unique_ratio"] for c in cols) - min(c["unique_ratio"] for c in cols)
			shared_columns.append(
				{
					"column_name": norm_name,
					"files": files_involved,
					"mean_unique_ratio": round(mean_ratio, 4),
					"uniqueness_similarity": round(max(0.0, 1 - variation), 4),
				}
			)

	id_columns = [c for c in column_registry if "id" in c["tags"] or c["normalized_column"].endswith("_id") or c["normalized_column"] == "id"]

	for source in id_columns:
		for target in id_columns:
			if source["file"] == target["file"]:
				continue

			source_base = _column_base_token(source["column"])
			target_base = _column_base_token(target["column"])

			token_overlap = len(_tokenize_column_name(source_base).intersection(_tokenize_column_name(target_base)))
			naming_match = (
				source_base == target_base
				or source_base in target_base
				or target_base in source_base
				or (source["normalized_column"].endswith("_id") and target["normalized_column"] == "id")
			)

			uniqueness_gap = abs(source["unique_ratio"] - target["unique_ratio"])
			uniqueness_compatible = uniqueness_gap <= 0.35

			if naming_match and uniqueness_compatible and (token_overlap > 0 or source_base == "id" or target_base == "id"):
				score = 0.0
				score += 0.45 if naming_match else 0.0
				score += 0.25 if token_overlap > 0 else 0.0
				score += max(0.0, 0.30 - min(0.30, uniqueness_gap))

				possible_foreign_keys.append(
					{
						"source_file": source["file"],
						"source_sheet": source["sheet"],
						"source_column": source["column"],
						"target_file": target["file"],
						"target_sheet": target["sheet"],
						"target_column": target["column"],
						"confidence_score": round(min(score, 1.0), 3),
						"reason": "Coincidencia de patrón nominal de clave e indicadores compatibles de unicidad.",
					}
				)

	def _fk_key(item: dict[str, Any]) -> tuple:
		return (
			item["source_file"],
			item["source_sheet"],
			item["source_column"],
			item["target_file"],
			item["target_sheet"],
			item["target_column"],
		)

	unique_fks: dict[tuple, dict[str, Any]] = {}
	for rel in possible_foreign_keys:
		key = _fk_key(rel)
		if key not in unique_fks or rel["confidence_score"] > unique_fks[key]["confidence_score"]:
			unique_fks[key] = rel

	possible_foreign_keys = sorted(unique_fks.values(), key=lambda x: x["confidence_score"], reverse=True)

	relationship_signal = len(shared_columns) + len([r for r in possible_foreign_keys if r["confidence_score"] >= 0.7])
	if relationship_signal >= 8:
		relationship_confidence = "alto"
	elif relationship_signal >= 3:
		relationship_confidence = "medio"
	else:
		relationship_confidence = "bajo"

	return {
		"shared_columns": shared_columns,
		"possible_foreign_keys": possible_foreign_keys,
		"relationship_confidence": relationship_confidence,
	}


def _detect_identifier_fragmentation(file_summaries: dict[str, SummaryDict]) -> dict[str, Any]:
	registry = _collect_cross_file_column_stats(file_summaries)
	id_columns = [
		item for item in registry
		if "id" in item.get("tags", [])
		or item.get("normalized_column", "").endswith("_id")
		or item.get("normalized_column") == "id"
	]

	by_base: dict[str, set[str]] = {}
	for col in id_columns:
		base = _column_base_token(col.get("column", ""))
		if not base:
			continue
		by_base.setdefault(base, set()).add(col.get("normalized_column", ""))

	fragmented_groups = {
		base: sorted(variants)
		for base, variants in by_base.items()
		if len([v for v in variants if v]) > 1
	}

	total_groups = max(len(by_base), 1)
	fragmentation_ratio = round(len(fragmented_groups) / total_groups, 3)

	if fragmentation_ratio >= 0.5:
		severity = "alta"
	elif fragmentation_ratio >= 0.2:
		severity = "media"
	else:
		severity = "baja"

	evidence = [
		f"Base '{base}' con variantes: {', '.join(variants[:4])}"
		for base, variants in sorted(fragmented_groups.items(), key=lambda x: len(x[1]), reverse=True)[:6]
	]

	return {
		"identifier_columns_detected": len(id_columns),
		"base_identifier_groups": len(by_base),
		"fragmented_groups": len(fragmented_groups),
		"fragmentation_ratio": fragmentation_ratio,
		"severity": severity,
		"evidence": evidence,
	}


def _detect_semantic_inconsistencies(file_summaries: dict[str, SummaryDict]) -> dict[str, Any]:
	registry = _collect_cross_file_column_stats(file_summaries)

	normalized_name_collisions: list[str] = []
	for file_name, summary in file_summaries.items():
		for sheet in summary.get("structure", {}).get("sheets", []):
			seen: dict[str, set[str]] = {}
			for col in sheet.get("column_names", []):
				norm = _normalize_identifier_name(col)
				seen.setdefault(norm, set()).add(str(col))
			for norm, originals in seen.items():
				if len(originals) >= 2:
					normalized_name_collisions.append(
						f"{file_name}/{sheet.get('sheet_name', 'UnknownSheet')} -> {norm}: {', '.join(sorted(originals)[:4])}"
					)

	by_normalized: dict[str, list[dict[str, Any]]] = {}
	for item in registry:
		by_normalized.setdefault(item.get("normalized_column", ""), []).append(item)

	tag_conflicts: list[str] = []
	for norm, items in by_normalized.items():
		if not norm or len(items) < 2:
			continue
		tag_signatures = {tuple(sorted(set(i.get("tags", [])))) for i in items}
		if len(tag_signatures) > 1:
			files = sorted({i.get("file", "") for i in items if i.get("file")})
			tag_conflicts.append(
				f"{norm} en {', '.join(files[:4])} con señales semánticas distintas: {sorted(tag_signatures)}"
			)

	dtype_hint_mismatches: list[str] = []
	for file_name, summary in file_summaries.items():
		for sheet in summary.get("structure", {}).get("sheets", []):
			dates = set(sheet.get("date_columns", []))
			for col, profile in sheet.get("column_profiles", {}).items():
				norm = _normalize_identifier_name(col)
				dtype = str(profile.get("dtype", "")).lower()
				if any(token in norm for token in ("date", "fecha", "periodo", "period", "month", "year")) and col not in dates:
					dtype_hint_mismatches.append(
						f"{file_name}/{sheet.get('sheet_name', 'UnknownSheet')}:{col} sugiere fecha pero no fue reconocido como fecha"
					)
				if any(token in norm for token in ("importe", "amount", "cost", "price", "revenue", "salario", "sueldo")) and ("int" not in dtype and "float" not in dtype):
					dtype_hint_mismatches.append(
						f"{file_name}/{sheet.get('sheet_name', 'UnknownSheet')}:{col} sugiere métrica numérica pero dtype={dtype}"
					)

	total_issues = len(normalized_name_collisions) + len(tag_conflicts) + len(dtype_hint_mismatches)
	if total_issues >= 12:
		severity = "alta"
	elif total_issues >= 5:
		severity = "media"
	else:
		severity = "baja"

	return {
		"severity": severity,
		"total_issues": total_issues,
		"normalized_name_collisions": normalized_name_collisions[:10],
		"cross_file_tag_conflicts": tag_conflicts[:10],
		"dtype_hint_mismatches": dtype_hint_mismatches[:10],
	}


def _evaluate_data_maturity(
	quality_diagnosis: dict[str, Any],
	governance_diagnosis: dict[str, Any],
	relationships: dict[str, Any],
	metrics_density: float,
) -> dict[str, Any]:
	score = 0
	drivers: list[str] = []

	avg_null = float(quality_diagnosis.get("average_null_percentage", 0.0))
	dup_pct = float(quality_diagnosis.get("duplicate_rows_percentage", 0.0))
	semantic_severity = quality_diagnosis.get("semantic_inconsistencies", {}).get("severity", "baja")
	fragmentation_severity = quality_diagnosis.get("identifier_fragmentation", {}).get("severity", "baja")

	if avg_null <= 10:
		score += 20
		drivers.append("nivel de nulos controlado")
	elif avg_null <= 20:
		score += 12
		drivers.append("nivel de nulos moderado")
	else:
		drivers.append("nulos elevados limitan confiabilidad")

	if dup_pct <= 2:
		score += 15
		drivers.append("duplicados bajo control")
	elif dup_pct <= 6:
		score += 8
		drivers.append("duplicidad moderada")
	else:
		drivers.append("duplicidad material")

	if semantic_severity == "baja":
		score += 12
	elif semantic_severity == "media":
		score += 6
	else:
		drivers.append("inconsistencias semánticas frecuentes")

	if fragmentation_severity == "baja":
		score += 12
	elif fragmentation_severity == "media":
		score += 6
	else:
		drivers.append("fragmentación de identificadores")

	rel_conf = relationships.get("relationship_confidence", "bajo")
	shared_cols = len(relationships.get("shared_columns", []))
	if rel_conf == "alto":
		score += 18
		drivers.append("integración inter-archivos sólida")
	elif rel_conf == "medio":
		score += 12
		drivers.append("integración inter-archivos parcial")
	else:
		score += 5
		drivers.append("integración inter-archivos débil")

	pk_coverage = float(governance_diagnosis.get("primary_key_coverage", 0.0))
	if pk_coverage >= 0.8:
		score += 13
		drivers.append("gobierno de claves consistente")
	elif pk_coverage >= 0.5:
		score += 8
		drivers.append("gobierno de claves parcialmente consistente")
	else:
		drivers.append("cobertura insuficiente de claves primarias")

	if metrics_density >= 2.5:
		score += 10
		drivers.append("alta densidad de métricas operativas")
	elif metrics_density >= 1.2:
		score += 6
		drivers.append("densidad media de métricas")
	else:
		drivers.append("baja densidad de métricas analíticas")

	score = int(min(100, score))
	if score < 35:
		level = "Reactivo"
	elif score < 55:
		level = "Operativo"
	elif score < 75:
		level = "Analítico"
	else:
		level = "Estratégico"

	if shared_cols == 0:
		drivers.append("no se observaron columnas compartidas entre archivos")

	return {
		"level": level,
		"score": score,
		"drivers": drivers[:8],
	}


def perform_data_discovery(file_summaries: dict) -> dict:
	relationships = detect_cross_file_relationships(file_summaries)
	semantic_inconsistencies = _detect_semantic_inconsistencies(file_summaries)
	identifier_fragmentation = _detect_identifier_fragmentation(file_summaries)

	total_files = len(file_summaries)
	total_sheets = 0
	total_rows = 0
	total_duplicates = 0
	null_values: list[float] = []
	domain_counts: dict[str, int] = {}
	critical_entities = {"id": 0, "date": 0, "amount": 0, "name": 0}
	pk_candidates_total = 0
	sheets_with_pk = 0
	temporal_columns = 0
	metric_columns = 0

	for summary in file_summaries.values():
		quality = summary.get("quality", {})
		null_values.append(float(quality.get("average_null_percentage", 0.0)))
		total_duplicates += int(quality.get("duplicate_rows", 0))

		classification = summary.get("classification", {})
		domain = classification.get("likely_dataset_type", "indeterminado")
		domain_counts[domain] = domain_counts.get(domain, 0) + 1
		temporal_columns += int(classification.get("date_columns_count", 0))
		metric_columns += int(classification.get("financial_metric_columns_count", 0))

		for sheet in summary.get("structure", {}).get("sheets", []):
			total_sheets += 1
			total_rows += int(sheet.get("rows", 0))
			pk_count = len(sheet.get("primary_key_candidates", []))
			pk_candidates_total += pk_count
			if pk_count > 0:
				sheets_with_pk += 1
			dominant = sheet.get("dominant_entity_types", {})
			for key in critical_entities:
				critical_entities[key] += int(dominant.get(key, 0))

	avg_null_pct = round(sum(null_values) / max(len(null_values), 1), 2)
	duplicate_pct = round((total_duplicates / max(total_rows, 1)) * 100, 2)
	primary_domain = max(domain_counts, key=domain_counts.get) if domain_counts else "indeterminado"
	primary_domain_es = _domain_label_es(primary_domain)

	pk_coverage = round(_safe_ratio(float(sheets_with_pk), float(max(total_sheets, 1))), 3)
	unique_id_strength = "bajo"
	if identifier_fragmentation.get("severity") == "baja" and pk_coverage >= 0.7:
		unique_id_strength = "alto"
	elif pk_coverage >= 0.4:
		unique_id_strength = "medio"

	naming_standardization = "baja"
	if semantic_inconsistencies.get("severity") == "baja" and identifier_fragmentation.get("severity") == "baja":
		naming_standardization = "alta"
	elif semantic_inconsistencies.get("severity") in {"baja", "media"}:
		naming_standardization = "media"

	growth_disorder_signals = 0
	if semantic_inconsistencies.get("severity") != "baja":
		growth_disorder_signals += 1
	if identifier_fragmentation.get("severity") != "baja":
		growth_disorder_signals += 1
	if avg_null_pct >= 15:
		growth_disorder_signals += 1
	if relationships.get("relationship_confidence", "bajo") == "bajo":
		growth_disorder_signals += 1

	scalability = "alta" if growth_disorder_signals <= 1 else "media" if growth_disorder_signals <= 2 else "limitada"

	data_quality_diagnosis = {
		"average_null_percentage": avg_null_pct,
		"duplicate_rows_percentage": duplicate_pct,
		"semantic_inconsistencies": semantic_inconsistencies,
		"identifier_fragmentation": identifier_fragmentation,
		"suspected_extreme_values_signal": "medio" if metric_columns > 0 and avg_null_pct >= 18 else "bajo",
	}

	governance_diagnosis = {
		"primary_key_coverage": pk_coverage,
		"uniqueness_control": unique_id_strength,
		"naming_standardization": naming_standardization,
		"growth_disorder_evidence": growth_disorder_signals,
		"structural_scalability": scalability,
	}

	metrics_density = _safe_ratio(float(metric_columns + temporal_columns), float(max(total_sheets, 1)))
	maturity = _evaluate_data_maturity(data_quality_diagnosis, governance_diagnosis, relationships, metrics_density)

	operational_insight = (
		f"El ecosistema representa principalmente procesos de {primary_domain_es}, con {total_files} archivo(s), {total_sheets} hoja(s) y {total_rows} registros. "
		f"Las señales operativas describen eventos recurrentes de negocio soportados por campos de identificación ({critical_entities['id']}), "
		f"temporalidad ({temporal_columns} columnas de fecha detectadas) y métricas operativas ({metric_columns} columnas financieras/magnitud). "
		f"Las entidades más críticas son aquellas con rol identificador y nominal, y el nivel de integración observado entre archivos es {relationships.get('relationship_confidence', 'bajo')}."
	)

	analytical_opportunities: list[str] = []
	if temporal_columns > 0:
		analytical_opportunities.append("Activar seguimiento temporal de desempeño, variaciones y estacionalidad operativa")
	if metric_columns > 0:
		analytical_opportunities.append("Definir KPIs de rendimiento, productividad y desviación basados en métricas ya presentes")
	if relationships.get("relationship_confidence") in {"medio", "alto"}:
		analytical_opportunities.append("Construir trazabilidad inter-archivo para seguimiento de proceso extremo a extremo")
	if critical_entities.get("name", 0) > 0:
		analytical_opportunities.append("Desarrollar segmentación por entidades nominales para comparar comportamiento operativo")
	if not analytical_opportunities:
		analytical_opportunities.append("Priorizar normalización de estructura antes de escalar casos analíticos complejos")

	strategic_risks: list[str] = []
	if avg_null_pct >= 20:
		strategic_risks.append("La alta incompletitud puede sesgar decisiones de dirección")
	if duplicate_pct >= 5:
		strategic_risks.append("La duplicidad estructural puede inflar indicadores de desempeño")
	if semantic_inconsistencies.get("severity") != "baja":
		strategic_risks.append("Las inconsistencias semánticas reducen comparabilidad entre áreas")
	if identifier_fragmentation.get("severity") != "baja":
		strategic_risks.append("La fragmentación de identificadores debilita trazabilidad y control")
	if relationships.get("relationship_confidence", "bajo") == "bajo":
		strategic_risks.append("La baja integración entre archivos limita visión corporativa unificada")

	priority_recommendations: list[str] = []
	if governance_diagnosis["primary_key_coverage"] < 0.7:
		priority_recommendations.append("Establecer política explícita de clave primaria por entidad y hoja")
	if governance_diagnosis["naming_standardization"] != "alta":
		priority_recommendations.append("Unificar diccionario de nombres técnicos y reglas de nomenclatura")
	if data_quality_diagnosis["average_null_percentage"] >= 15:
		priority_recommendations.append("Implantar controles preventivos de captura para reducir nulos críticos")
	if relationships.get("relationship_confidence", "bajo") == "bajo":
		priority_recommendations.append("Definir identificadores corporativos compartidos para integración inter-archivo")
	if not priority_recommendations:
		priority_recommendations.append("Mantener gobierno actual e institucionalizar revisión trimestral de calidad")

	return {
		"operational_insight": operational_insight,
		"data_quality_diagnosis": data_quality_diagnosis,
		"governance_diagnosis": governance_diagnosis,
		"analytical_opportunities": analytical_opportunities,
		"maturity_level": maturity["level"],
		"strategic_risks": strategic_risks,
		"priority_recommendations": priority_recommendations,
	}


def generate_ecosystem_summary(ecosystem_data: dict) -> str:
	files = ecosystem_data.get("files", {})
	cross = ecosystem_data.get("cross_file_analysis", {})
	discovery = ecosystem_data.get("data_discovery_report", {})

	total_files = len(files)
	excel_files_count = sum(1 for name in files if str(name).lower().endswith(".xlsx"))
	csv_files_count = sum(1 for name in files if str(name).lower().endswith(".csv"))
	domain_counts: dict[str, int] = {}
	avg_null_values: list[float] = []

	for summary in files.values():
		domain = summary.get("classification", {}).get("likely_dataset_type", "indeterminado")
		domain_counts[domain] = domain_counts.get(domain, 0) + 1
		avg_null_values.append(float(summary.get("quality", {}).get("average_null_percentage", 0.0)))

	covered_domains = sorted(_domain_label_es(key) for key in domain_counts.keys())
	avg_null_pct = round(sum(avg_null_values) / max(len(avg_null_values), 1), 2)
	shared_cols = len(cross.get("shared_columns", []))
	fk_candidates = len(cross.get("possible_foreign_keys", []))
	fragmented = total_files >= 4 and shared_cols < max(2, total_files // 2)
	fragmentation_level = "alta" if fragmented else "moderada" if total_files >= 3 else "baja"
	risk_level = "alto" if avg_null_pct >= 25 else "medio" if avg_null_pct >= 12 else "bajo"
	maturity = discovery.get("maturity_level", "Operativo")
	opportunities = discovery.get("analytical_opportunities", [])
	main_opportunity = opportunities[0] if opportunities else "fortalecer estandarización antes de ampliar analítica"

	return (
		f"El ecosistema de datos está compuesto por {excel_files_count} archivo(s) Excel y {csv_files_count} archivo(s) CSV ({total_files} en total). "
		f"Los dominios de negocio cubiertos son: {', '.join(covered_domains) if covered_domains else 'no determinado'}. "
		f"El nivel estimado de fragmentación es {fragmentation_level}, con {shared_cols} columnas compartidas y {fk_candidates} posibles relaciones entre archivos. "
		f"El riesgo estructural global se considera {risk_level}, con un promedio de nulos de {avg_null_pct}%. "
		f"La madurez data-driven estimada es {maturity}. "
		f"Palanca prioritaria sugerida: {main_opportunity}."
	)


def _read_csv_with_fallbacks(path: Path) -> pd.DataFrame:
	encodings = ["utf-8", "latin-1"]
	delimiters: list[str | None] = [None, ",", ";", "\t"]
	errors: list[str] = []

	for encoding in encodings:
		for delimiter in delimiters:
			try:
				if delimiter is None:
					df = pd.read_csv(path, sep=None, engine="python", encoding=encoding)
					delimiter_label = "auto"
				else:
					df = pd.read_csv(path, sep=delimiter, engine="python", encoding=encoding)
					delimiter_label = repr(delimiter)

				if df.shape[1] <= 1 and delimiter in {",", ";", "\t"}:
					errors.append(
						f"encoding={encoding}, delimiter={delimiter_label}: se detectó una única columna"
					)
					continue

				return df
			except Exception as exc:
				delimiter_label = "auto" if delimiter is None else repr(delimiter)
				errors.append(f"encoding={encoding}, delimiter={delimiter_label}: {exc}")

	raise RuntimeError(
		f"No se pudo parsear el CSV '{path.name}' tras probar múltiples delimitadores y codificaciones. "
		f"Detalles: {' | '.join(errors[:8])}"
	)


def load_tabular_file(path: Path) -> dict[str, pd.DataFrame]:
	ext = path.suffix.lower()
	if ext == ".xlsx":
		try:
			sheets = pd.read_excel(path, sheet_name=None)
		except Exception as exc:
			raise RuntimeError(f"Error al leer Excel '{path.name}': {exc}") from exc
		if not sheets:
			raise ValueError(f"El archivo Excel '{path.name}' no contiene hojas legibles")
		return sheets

	if ext == ".csv":
		df = _read_csv_with_fallbacks(path)
		sheet_name = path.stem or "Sheet1"
		return {sheet_name: df}

	raise ValueError(f"Formato no soportado: '{path.suffix}'. Se admiten .xlsx y .csv")


def analyze_data_ecosystem(folder_path: str | Path) -> dict:
	folder = Path(folder_path)
	if not folder.exists():
		raise FileNotFoundError(f"La carpeta no existe: {folder}")

	tabular_files = sorted(
		[
			f for f in folder.iterdir()
			if f.is_file() and f.suffix.lower() in {".xlsx", ".csv"} and not f.name.startswith("~$")
		]
	)
	if not tabular_files:
		raise ValueError(f"No se encontraron archivos .xlsx o .csv en la carpeta: {folder}")

	file_summaries: dict[str, SummaryDict] = {}
	for file in tabular_files:
		file_summaries[file.name] = summarize_tabular_file(file)

	cross_file_analysis = detect_cross_file_relationships(file_summaries)
	data_discovery_report = perform_data_discovery(file_summaries)

	ecosystem_data = {
		"ecosystem_summary": "",
		"files": file_summaries,
		"cross_file_analysis": cross_file_analysis,
		"data_discovery_report": data_discovery_report,
	}
	ecosystem_data["ecosystem_summary"] = generate_ecosystem_summary(ecosystem_data)

	return ecosystem_data


def summarize_tabular_file(file_path: str | Path, llm_enhancer: LLMEnhancer | None = None) -> SummaryDict:
	path = Path(file_path)
	if not path.exists():
		raise FileNotFoundError(f"Archivo tabular no encontrado: {path}")

	try:
		sheets = load_tabular_file(path)
	except Exception as exc:
		raise RuntimeError(f"No se pudo leer el archivo tabular '{path}': {exc}") from exc

	if not sheets:
		raise ValueError("El archivo no contiene tablas/hojas legibles")

	sheet_summaries = [profile_sheet(df, sheet_name) for sheet_name, df in sheets.items()]

	total_rows = int(sum(s["rows"] for s in sheet_summaries))
	total_columns = int(sum(s["columns"] for s in sheet_summaries))
	all_column_names = [col for sheet in sheet_summaries for col in sheet["column_names"]]

	unique_ratios = []
	for sheet in sheet_summaries:
		rows = max(sheet["rows"], 1)
		for info in sheet["column_profiles"].values():
			unique_ratios.append(info["unique_values"] / rows)

	domain_classification = _classify_dataset_type(all_column_names)
	date_columns = [col for sheet in sheet_summaries for col in sheet["date_columns"]]
	financial_columns = [col for sheet in sheet_summaries for col in sheet["financial_metric_columns"]]

	classification = {
		"likely_dataset_type": domain_classification["dominant_domain"],
		"classification_votes": domain_classification["votes"],
		"domain_confidence_score": domain_classification["confidence_score"],
		"domain_confidence_level": _confidence_level_es(domain_classification["confidence_score"]),
		"all_domain_scores": domain_classification["all_domain_scores"],
		"top_detected_keywords": domain_classification["top_keywords"],
		"domain_rule_signals": domain_classification.get("rule_signals", {}),
		"data_model": _classify_data_model(
			total_rows=total_rows,
			avg_unique_ratio=(sum(unique_ratios) / max(len(unique_ratios), 1)),
			date_columns_count=len(date_columns),
		),
		"date_columns_count": len(date_columns),
		"financial_metric_columns_count": len(financial_columns),
	}

	structure = {
		"file": str(path),
		"total_sheets": len(sheet_summaries),
		"total_rows": total_rows,
		"total_columns": total_columns,
		"sheets": sheet_summaries,
	}

	quality = _aggregate_quality(sheet_summaries)

	sheet_content_summaries = {
		sheet["sheet_name"]: generate_sheet_content_summary(sheet)
		for sheet in sheet_summaries
	}
	workbook_content_summary = generate_workbook_content_summary(sheet_summaries)

	result: SummaryDict = {
		"structure": structure,
		"quality": quality,
		"classification": classification,
		"content_summary": {
			"workbook_summary": workbook_content_summary,
			"sheets": sheet_content_summaries,
		},
		"executive_summary": _generate_executive_summary(structure, quality, classification),
		"technical_summary": _generate_technical_summary(structure, quality, classification),
	}

	if llm_enhancer is not None:
		try:
			result["executive_summary"] = llm_enhancer(result["executive_summary"], result)
		except Exception as exc:
			result["llm_enhancer_warning"] = f"LLM enhancer failed: {exc}"

	return result


def summarize_excel_file(file_path: str | Path, llm_enhancer: LLMEnhancer | None = None) -> SummaryDict:
	return summarize_tabular_file(file_path=file_path, llm_enhancer=llm_enhancer)


if __name__ == "__main__":
	sample_path = Path("raw_data")

	try:
		ecosystem = analyze_data_ecosystem(sample_path)
		print("=" * 80)
		print("🌐 Resumen Ejecutivo del Ecosistema")
		print("=" * 80)
		print(ecosystem["ecosystem_summary"])

		print("\n🧭 Data Discovery Empresarial")
		report = ecosystem["data_discovery_report"]
		print(report["operational_insight"])
		print(f"Madurez data-driven: {report['maturity_level']}")
		print(f"Riesgos estratégicos detectados: {len(report['strategic_risks'])}")

		print("\n🔗 Detección de Relaciones")
		print(f"Confianza global: {ecosystem['cross_file_analysis']['relationship_confidence']}")
		print(f"Columnas compartidas: {len(ecosystem['cross_file_analysis']['shared_columns'])}")
		print(f"Posibles claves foráneas: {len(ecosystem['cross_file_analysis']['possible_foreign_keys'])}")
	except Exception as exc:
		print(f"❌ Error en análisis de ecosistema: {exc}")