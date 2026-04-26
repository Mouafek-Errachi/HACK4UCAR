from __future__ import annotations

import json
import os
import time
import concurrent.futures
from statistics import mean
from dataclasses import dataclass
from typing import Any

import requests
from openai import OpenAI

from src.db import fetch_df


@dataclass(frozen=True)
class AgentFinding:
    agent: str
    axis: str
    title: str
    details: str
    priority: str
    source: str = "groq_llm"


PRIORITY_ORDER = {"high": 0, "medium": 1, "low": 2}
WORLD_BANK_ENDPOINT = "https://api.worldbank.org/v2/country/{country}/indicator/{indicator}?format=json&per_page=30"
EXTERNAL_CACHE_TTL_SECONDS = 6 * 3600
_external_context_cache: dict[str, Any] = {"expires_at": 0.0, "data": {}}

AXIS_EXPERTISE: dict[str, str] = {
    "academic": "expert en pédagogie universitaire, réussite étudiante et rétention",
    "employment": "expert en employabilité des diplômés et partenariats entreprise",
    "finance": "expert en pilotage financier universitaire et optimisation budgétaire",
    "esg": "expert en transition énergétique, sobriété carbone et performance ESG campus",
    "hr": "expert en ressources humaines universitaires et développement des compétences",
    "research": "expert en stratégie de recherche, publications et financement scientifique",
    "infrastructure": "expert en exploitation d'infrastructures campus et disponibilité IT",
    "partnership": "expert en coopération internationale, mobilité académique et réseaux",
}

AXIS_INDICATORS: dict[str, tuple[tuple[str, str], ...]] = {
    "academic": (("SE.TER.ENRR", "Taux brut de scolarisation tertiaire"),),
    "employment": (("SL.UEM.1524.ZS", "Taux de chômage des jeunes"),),
    "finance": (("NE.CON.GOVT.ZS", "Dépense finale du gouvernement (% PIB)"),),
    "esg": (
        ("EN.ATM.CO2E.PC", "Émissions CO2 (tonnes/habitant)"),
        ("EG.USE.PCAP.KG.OE", "Consommation énergétique par habitant"),
    ),
    "hr": (("SL.TLF.CACT.ZS", "Taux de participation à la population active"),),
    "research": (
        ("GB.XPD.RSDV.GD.ZS", "Dépense R&D (% PIB)"),
        ("IP.JRN.ARTC.SC", "Articles scientifiques"),
    ),
    "infrastructure": (("IT.NET.USER.ZS", "Utilisateurs Internet (% population)"),),
    "partnership": (("BX.KLT.DINV.WD.GD.ZS", "IDE net (% PIB)"),),
}


def _trend_values(trend: list[dict[str, Any]]) -> list[float]:
    values: list[float] = []
    for item in trend:
        value = item.get("value")
        if value is None:
            continue
        try:
            values.append(float(value))
        except (TypeError, ValueError):
            continue
    return values


def _normalize_priority(priority: str | None) -> str:
    if not priority:
        return "medium"
    p = str(priority).strip().lower()
    if p not in PRIORITY_ORDER:
        return "medium"
    return p


def _to_json(data: Any) -> str:
    return json.dumps(data, ensure_ascii=False, default=str)


def _fetch_first_row(query: str, params: tuple[Any, ...] | None = None) -> dict[str, Any]:
    df = fetch_df(query, params=params)
    if df.empty:
        return {}
    row = df.iloc[0].to_dict()
    return {str(k): v for k, v in row.items()}


def _fetch_rows(query: str, params: tuple[Any, ...] | None = None) -> list[dict[str, Any]]:
    df = fetch_df(query, params=params)
    if df.empty:
        return []
    return [{str(k): v for k, v in row.items()} for row in df.to_dict(orient="records")]


def _parse_groq_recommendations(content: str, fallback_title: str) -> list[dict[str, str]]:
    obj = json.loads(content)
    if not isinstance(obj, dict):
        return []
    items = obj.get("recommendations", [])
    if not isinstance(items, list):
        return []

    safe_items: list[dict[str, str]] = []
    for item in items[:3]:
        if not isinstance(item, dict):
            continue
        title = str(item.get("title", fallback_title)).strip()
        details = str(item.get("details", "")).strip()
        priority = _normalize_priority(item.get("priority"))
        if not title or not details:
            continue
        safe_items.append({"title": title, "details": details, "priority": priority})
    return safe_items


def _groq_client() -> OpenAI | None:
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        return None
    return OpenAI(api_key=api_key, base_url="https://api.groq.com/openai/v1")


_groq_cache: dict[str, Any] = {}
GROQ_CACHE_TTL = 600  # 10 minutes cache for AI recommendations

def _groq_generate_json(prompt: str, model: str, temperature: float) -> list[dict[str, str]]:
    import hashlib
    prompt_hash = hashlib.md5(prompt.encode()).hexdigest()
    now = time.time()
    
    # Check cache
    if prompt_hash in _groq_cache:
        entry = _groq_cache[prompt_hash]
        if now < entry["expires_at"]:
            return entry["data"]

    client = _groq_client()
    if client is None:
        return []

    # Retry logic for rate limits
    max_retries = 3
    for attempt in range(max_retries):
        try:
            response = client.chat.completions.create(
                model=model,
                messages=[{"role": "user", "content": prompt}],
                temperature=temperature,
                response_format={"type": "json_object"} if "llama-3" in model.lower() or "mixtral" in model.lower() else None
            )
            output_text = response.choices[0].message.content or ""
            if not output_text:
                return []

            # Strip markdown
            if "```json" in output_text:
                output_text = output_text.split("```json")[1].split("```")[0].strip()
            elif "```" in output_text:
                output_text = output_text.split("```")[1].split("```")[0].strip()

            result = _parse_groq_recommendations(output_text, fallback_title="Recommandation")
            
            # Save to cache
            _groq_cache[prompt_hash] = {
                "expires_at": now + GROQ_CACHE_TTL,
                "data": result
            }
            return result

        except Exception as err:
            if "429" in str(err) and attempt < max_retries - 1:
                wait_time = 2 * (attempt + 1)
                print(f"Rate limit hit (429), waiting {wait_time}s before retry {attempt + 1}...")
                time.sleep(wait_time)
                continue
            print(f"Groq API call error: {err}")
            return []
    
    return []


def _groq_generate_text(prompt: str, model: str, temperature: float) -> str:
    import hashlib
    prompt_hash = hashlib.md5(prompt.encode()).hexdigest()
    now = time.time()
    
    if prompt_hash in _groq_cache:
        entry = _groq_cache[prompt_hash]
        if now < entry["expires_at"]:
            return entry["data"]

    client = _groq_client()
    if client is None:
        return ""

    max_retries = 3
    for attempt in range(max_retries):
        try:
            response = client.chat.completions.create(
                model=model,
                messages=[{"role": "user", "content": prompt}],
                temperature=temperature,
            )
            output_text = response.choices[0].message.content or ""
            if output_text:
                _groq_cache[prompt_hash] = {
                    "expires_at": now + GROQ_CACHE_TTL,
                    "data": output_text
                }
                return output_text
        except Exception as err:
            if "429" in str(err) and attempt < max_retries - 1:
                wait_time = 2 * (attempt + 1)
                time.sleep(wait_time)
                continue
            return ""
    return ""


def _groq_anomaly_interpreter(axis: str, anomalies: list[dict[str, Any]]) -> str:
    if not anomalies:
        return ""
    model = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
    prompt = f"""Tu es un analyste de données expert du campus universitaire.
Voici des anomalies détectées par nos modèles ML pour la section '{axis}' :
{_to_json(anomalies)}

Interprète ces anomalies en un seul paragraphe concis (maximum 3 phrases). Précise si c'est globalement positif (bon sens) ou négatif (mauvais sens), et donne une explication probable. Réponds uniquement avec le texte de l'interprétation, sans introduction ni conclusion."""
    return _groq_generate_text(prompt, model=model, temperature=0.3)


def _sub_agent_analyze(axis: str, metric_name: str, value: Any) -> str:
    prompt = f"Tu es un analyste expert du campus universitaire. Analyse la métrique '{metric_name}' de l'axe '{axis}' dont la valeur est {value}. Évalue ce résultat en une seule phrase courte (est-ce positif, négatif ou neutre ?)."
    model = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
    return _groq_generate_text(prompt, model, temperature=0.2)


def generate_report_multi_agent(payload: dict[str, Any], axis: str) -> str:
    kpi_data = payload.get('kpis', {}).get(axis, {})
    if not kpi_data:
        return "Aucune donnée disponible pour générer le rapport."

    # 1. Étape Map : Lancer un agent par donnée brute
    sub_agent_analyses = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as executor:
        future_to_metric = {
            executor.submit(_sub_agent_analyze, axis, k, v): k 
            for k, v in kpi_data.items()
        }
        for future in concurrent.futures.as_completed(future_to_metric):
            metric = future_to_metric[future]
            try:
                analysis = future.result()
                if analysis:
                    sub_agent_analyses[metric] = analysis
            except Exception as exc:
                print(f"Sub-agent error for {metric}: {exc}")

    if not sub_agent_analyses:
        return "Échec de la génération des analyses individuelles par les agents."

    # 2. Étape Reduce : Agent Synthétiseur
    analyses_text = "\n".join([f"- {k}: {v}" for k, v in sub_agent_analyses.items()])
    
    synthesizer_prompt = f"""Tu es le Rédacteur en Chef du comité de direction (axe {axis}).
Voici les évaluations de tes sous-agents spécialisés pour chaque indicateur :
{analyses_text}

Ta mission : Rédige un rapport exécutif synthétique (en français, maximum 4 phrases) qui résume la performance globale de la section. Le rapport doit être un texte fluide et professionnel basé UNIQUEMENT sur ces analyses. Pas de listes à puces ni d'intro."""

    model = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
    final_report = _groq_generate_text(synthesizer_prompt, model, temperature=0.4)
    
    if not final_report:
        return f"Analyses générées mais échec de la synthèse finale :\n{analyses_text}"
        
    return final_report


def infrastructure_agent(payload: dict[str, Any]) -> list[AgentFinding]:
    infra = payload.get("kpis", {}).get("infrastructure", {})
    findings: list[AgentFinding] = []

    occupancy = float(infra.get("occupancy_rate", 0) or 0)
    it_availability = float(infra.get("it_availability_rate", 100) or 100)
    backlog = float(infra.get("maintenance_backlog", 0) or 0)
    equipment = float(infra.get("equipment_condition_good_pct", 100) or 100)

    if occupancy > 85 and it_availability < 97:
        findings.append(
            AgentFinding(
                agent="infrastructure_agent",
                axis="infrastructure",
                title="Réduire la pression d'occupation de pointe",
                details="Le taux d'occupation est élevé tandis que la disponibilité IT est inférieure à l'objectif. Rééquilibrez le calendrier et ajoutez des fenêtres de maintenance IT préventive.",
                priority="high",
                source="rule_based",
            )
        )
    if backlog > 15:
        findings.append(
            AgentFinding(
                agent="infrastructure_agent",
                axis="infrastructure",
                title="Exécuter un sprint de réduction du backlog de maintenance",
                details="Le backlog de maintenance est élevé. Priorisez les équipements critiques/sécurité et suivez la réduction hebdomadaire.",
                priority="high",
                source="rule_based",
            )
        )
    if equipment < 90:
        findings.append(
            AgentFinding(
                agent="infrastructure_agent",
                axis="infrastructure",
                title="Améliorer la condition de base des actifs",
                details="La condition des équipements est inférieure au seuil de référence. Lancez le remplacement du cycle de vie et standardisez les inspections.",
                priority="medium",
                source="rule_based",
            )
        )

    return findings


def energy_co2_agent(payload: dict[str, Any], realtime: dict[str, Any]) -> list[AgentFinding]:
    esg = payload.get("kpis", {}).get("esg", {})
    trend = payload.get("trends", {}).get("esg", [])
    values = _trend_values(trend)
    findings: list[AgentFinding] = []

    total_energy = float(esg.get("total_energy_kwh", 0) or 0)
    total_co2 = float(esg.get("total_co2_kg", 0) or 0)
    if total_energy > 0:
        carbon_intensity = total_co2 / total_energy
        if carbon_intensity > 0.45:
            findings.append(
                AgentFinding(
                    agent="energy_co2_agent",
                    axis="esg",
                    title="Réduire l'intensité carbone du campus",
                    details="Le CO2 par kWh est élevé. Priorisez le déplacement de charge, les plannings HVAC efficaces et des contrats d'approvisionnement plus propres.",
                    priority="high",
                    source="rule_based",
                )
            )

    if len(values) >= 2 and values[-1] > values[0] * 1.08:
        findings.append(
            AgentFinding(
                agent="energy_co2_agent",
                axis="esg",
                title="Inverser la tendance à la hausse de l'énergie",
                details="La tendance énergétique est en hausse sur les dernières périodes. Réalisez des audits par bâtiment et déployez des contrôles de réponse à la demande.",
                priority="medium",
                source="rule_based",
            )
        )

    rt_series = realtime.get("series", []) if isinstance(realtime, dict) else []
    if len(rt_series) >= 8:
        latest = rt_series[-8:]
        high_peaks = [row for row in latest if float(row.get("occupancy_pct", 0) or 0) < 40 and float(row.get("energy_kwh", 0) or 0) > 40]
        if high_peaks:
            findings.append(
                AgentFinding(
                    agent="energy_co2_agent",
                    axis="esg",
                    title="Réduire le gaspillage d'énergie en dehors des heures d'ouverture",
                    details="Des pics d'énergie apparaissent pendant les faibles périodes d'occupation. Ajoutez des politiques d'extinction automatique pour l'éclairage/CVC/clusters IT.",
                    priority="high",
                    source="rule_based",
                )
            )

    return findings


def iso_certification_agent(payload: dict[str, Any]) -> list[AgentFinding]:
    iso = payload.get("kpis", {}).get("iso", {})
    findings: list[AgentFinding] = []

    progress_9001 = float(iso.get("iso_9001_progress", 0) or 0)
    progress_21001 = float(iso.get("iso_21001_progress", 0) or 0)
    steps_done = int(iso.get("steps_completed", 0) or 0)
    total_steps = int(iso.get("total_steps", 0) or 0)
    non_conformities = int(iso.get("non_conformities", 0) or 0)

    if progress_9001 < 50:
        findings.append(
            AgentFinding(
                agent="iso_certification_agent",
                axis="iso",
                title="Accélérer la mise en conformité ISO 9001",
                details=f"Le progrès actuel ({progress_9001}%) est insuffisant. Priorisez l'audit blanc du Système de Management de la Qualité (QMS).",
                priority="high",
                source="rule_based",
            )
        )

    if non_conformities > 5:
        findings.append(
            AgentFinding(
                agent="iso_certification_agent",
                axis="iso",
                title="Plan d'actions correctives (CAPA) urgent",
                details=f"{non_conformities} non-conformités détectées. Un plan de remédiation est nécessaire avant l'audit de certification final.",
                priority="high",
                source="rule_based",
            )
        )

    if total_steps > 0 and steps_done / total_steps < 0.7:
        findings.append(
            AgentFinding(
                agent="iso_certification_agent",
                axis="iso",
                title="Finaliser la documentation des processus",
                details=f"L'avancement des étapes ({steps_done}/{total_steps}) suggère un retard dans la formalisation des procédures ISO 21001.",
                priority="medium",
                source="rule_based",
            )
        )

    return findings


def _fetch_world_bank_indicator(indicator: str, label: str, country: str = "TN") -> dict[str, Any]:
    url = WORLD_BANK_ENDPOINT.format(country=country, indicator=indicator)
    response = requests.get(url, timeout=15)
    response.raise_for_status()
    payload = response.json()
    if not isinstance(payload, list) or len(payload) < 2 or not isinstance(payload[1], list):
        return {"label": label, "indicator": indicator, "values": []}

    points: list[dict[str, Any]] = []
    for row in payload[1]:
        if not isinstance(row, dict):
            continue
        value = row.get("value")
        date = row.get("date")
        if value is None or date is None:
            continue
        points.append({"year": str(date), "value": float(value)})

    points.sort(key=lambda x: x["year"])
    latest = points[-1] if points else None
    prev = points[-2] if len(points) >= 2 else None
    return {
        "label": label,
        "indicator": indicator,
        "latest_year": latest["year"] if latest else None,
        "latest_value": latest["value"] if latest else None,
        "previous_value": prev["value"] if prev else None,
        "values": points[-6:],
    }


def _get_external_benchmarks() -> dict[str, Any]:
    now = time.time()
    cached = _external_context_cache.get("data", {})
    expires_at = float(_external_context_cache.get("expires_at", 0.0))
    if cached and now < expires_at:
        return cached

    axis_benchmarks: dict[str, Any] = {}
    for axis, indicators in AXIS_INDICATORS.items():
        axis_stats: list[dict[str, Any]] = []
        for indicator, label in indicators:
            try:
                axis_stats.append(_fetch_world_bank_indicator(indicator, label))
            except requests.RequestException as err:
                axis_stats.append({"label": label, "indicator": indicator, "error": str(err)})
        axis_benchmarks[axis] = axis_stats

    data = {"source": "world_bank_api", "country": "Tunisia", "benchmarks": axis_benchmarks}
    _external_context_cache["expires_at"] = now + EXTERNAL_CACHE_TTL_SECONDS
    _external_context_cache["data"] = data
    return data


def _load_additional_db_stats() -> dict[str, Any]:
    stats: dict[str, Any] = {}

    stats["academic"] = {
        "latest_dropout_and_completion": _fetch_first_row(
            """
            SELECT academic_year,
                   COUNT(*) FILTER (WHERE status = 'dropped_out') AS dropped_out_students,
                   COUNT(*) FILTER (WHERE status = 'completed_year') AS completed_students,
                   COUNT(*) AS total_records
            FROM fact_enrollment
            GROUP BY academic_year
            ORDER BY academic_year DESC
            LIMIT 1
            """
        ),
        "grade_distribution_recent": _fetch_rows(
            """
            SELECT academic_year, grade_letter, COUNT(*) AS grade_count
            FROM fact_grades
            GROUP BY academic_year, grade_letter
            ORDER BY academic_year DESC, grade_count DESC
            LIMIT 8
            """
        ),
    }

    stats["employment"] = {
        "employment_outcome_latest": _fetch_first_row(
            """
            SELECT survey_year,
                   ROUND(100.0 * AVG(CASE WHEN employed_within_6m THEN 1 ELSE 0 END), 2) AS employed_6m_pct,
                   ROUND(100.0 * AVG(CASE WHEN employed_within_12m THEN 1 ELSE 0 END), 2) AS employed_12m_pct,
                   ROUND(AVG(days_to_employment), 2) AS avg_days_to_employment
            FROM fact_employment_outcome
            GROUP BY survey_year
            ORDER BY survey_year DESC
            LIMIT 1
            """
        ),
        "top_employer_sectors": _fetch_rows(
            """
            SELECT employer_sector, COUNT(*) AS hires
            FROM fact_employment_outcome
            WHERE employer_sector IS NOT NULL
            GROUP BY employer_sector
            ORDER BY hires DESC
            LIMIT 5
            """
        ),
    }

    stats["finance"] = {
        "latest_budget_health": _fetch_first_row(
            """
            SELECT fiscal_year,
                   ROUND(SUM(allocated_amount), 2) AS allocated,
                   ROUND(SUM(consumed_amount), 2) AS consumed,
                   ROUND(100.0 * SUM(consumed_amount) / NULLIF(SUM(allocated_amount), 0), 2) AS execution_rate_pct
            FROM fact_budget
            GROUP BY fiscal_year
            ORDER BY fiscal_year DESC
            LIMIT 1
            """
        ),
        "top_spend_categories": _fetch_rows(
            """
            SELECT c.category_name, ROUND(SUM(e.amount), 2) AS total_spent
            FROM fact_expenditure e
            JOIN dim_budget_category c ON c.category_id = e.category_id
            GROUP BY c.category_name
            ORDER BY total_spent DESC
            LIMIT 5
            """
        ),
    }

    stats["esg"] = {
        "energy_mix_recent": _fetch_rows(
            """
            SELECT TO_CHAR(month, 'YYYY-MM') AS month,
                   ROUND(SUM(electricity_kwh), 2) AS electricity_kwh,
                   ROUND(SUM(gas_kwh), 2) AS gas_kwh,
                   ROUND(SUM(solar_kwh), 2) AS solar_kwh,
                   ROUND(SUM(co2_kg), 2) AS co2_kg
            FROM fact_energy
            GROUP BY month
            ORDER BY month DESC
            LIMIT 6
            """
        ),
        "waste_performance_recent": _fetch_rows(
            """
            SELECT TO_CHAR(month, 'YYYY-MM') AS month,
                   ROUND(SUM(total_waste_kg), 2) AS total_waste_kg,
                   ROUND(SUM(recycled_kg + composted_kg), 2) AS recovered_kg
            FROM fact_waste
            GROUP BY month
            ORDER BY month DESC
            LIMIT 6
            """
        ),
    }

    stats["hr"] = {
        "headcount_by_role": _fetch_rows(
            """
            SELECT role_type, COUNT(*) AS active_staff
            FROM dim_staff
            WHERE is_active = TRUE
            GROUP BY role_type
            ORDER BY active_staff DESC
            """
        ),
        "training_certification_recent": _fetch_first_row(
            """
            SELECT academic_year,
                   ROUND(SUM(hours), 2) AS total_training_hours,
                   ROUND(100.0 * AVG(CASE WHEN is_certified THEN 1 ELSE 0 END), 2) AS certification_rate_pct
            FROM fact_training
            GROUP BY academic_year
            ORDER BY academic_year DESC
            LIMIT 1
            """
        ),
    }

    stats["research"] = {
        "research_quality_latest": _fetch_first_row(
            """
            SELECT publication_year,
                   COUNT(*) AS publications,
                   ROUND(AVG(citation_count), 2) AS avg_citations,
                   ROUND(100.0 * AVG(CASE WHEN is_international THEN 1 ELSE 0 END), 2) AS international_share_pct
            FROM fact_publication
            GROUP BY publication_year
            ORDER BY publication_year DESC
            LIMIT 1
            """
        ),
        "project_portfolio": _fetch_rows(
            """
            SELECT status, COUNT(*) AS projects, ROUND(SUM(funding_amount), 2) AS funding
            FROM fact_research_project
            GROUP BY status
            ORDER BY projects DESC
            """
        ),
    }

    stats["infrastructure"] = {
        "it_equipment_health": _fetch_rows(
            """
            SELECT condition, COUNT(*) AS equipment_count
            FROM fact_it_equipment
            GROUP BY condition
            ORDER BY equipment_count DESC
            """
        ),
        "room_usage_recent": _fetch_first_row(
            """
            SELECT ROUND(100.0 * AVG(CASE WHEN is_occupied THEN 1 ELSE 0 END), 2) AS occupancy_pct_last_90d,
                   COUNT(*) AS slot_count
            FROM fact_room_usage
            WHERE usage_date >= CURRENT_DATE - INTERVAL '90 days'
            """
        ),
    }

    stats["partnership"] = {
        "agreement_health": _fetch_first_row(
            """
            SELECT COUNT(*) FILTER (WHERE status = 'active') AS active_agreements,
                   COUNT(*) FILTER (
                       WHERE status = 'active' AND end_date IS NOT NULL AND end_date <= CURRENT_DATE + INTERVAL '180 days'
                   ) AS expiring_in_180d
            FROM fact_agreement
            """
        ),
        "mobility_recent": _fetch_rows(
            """
            SELECT academic_year, direction, COUNT(*) AS participants
            FROM fact_student_mobility
            GROUP BY academic_year, direction
            ORDER BY academic_year DESC, participants DESC
            LIMIT 8
            """
        ),
    }

    return stats


def _axis_prompt(
    axis: str,
    payload: dict[str, Any],
    realtime: dict[str, Any],
    db_stats: dict[str, Any],
    web_context: dict[str, Any],
    base_findings: list[AgentFinding],
) -> str:
    expertise = AXIS_EXPERTISE.get(axis, "expert en pilotage de performance universitaire")
    axis_kpis = payload.get("kpis", {}).get(axis, {})
    axis_trend = payload.get("trends", {}).get(axis, [])
    relevant_realtime = realtime.get("series", [])[-12:] if axis == "esg" and isinstance(realtime, dict) else []
    findings_slice = [{"axis": f.axis, "title": f.title, "priority": f.priority} for f in base_findings[-8:]]

    return f"""Tu es un {expertise}.
Génère EXACTEMENT 3 recommandations actionnables pour l'axe "{axis}" d'un campus universitaire.

RÈGLES:
1) Appuie-toi sur les données KPI de la base + statistiques DB hors dashboard + benchmarks internet ci-dessous.
2) Chaque recommandation doit inclure au moins un indicateur chiffré issu des données.
3) Sois concret: action, impact attendu, indicateur de suivi.
4) Réponds STRICTEMENT au format JSON: {{"recommendations":[{{"title":"...","details":"...","priority":"high|medium|low"}}]}}

DONNÉES KPI AXE:
{_to_json(axis_kpis)}

TENDANCE AXE:
{_to_json(axis_trend)}

STATISTIQUES COMPLÉMENTAIRES DB (hors dashboard):
{_to_json(db_stats)}

BENCHMARKS INTERNET (Tunisie, source World Bank):
{_to_json(web_context)}

CONTEXTE TEMPS RÉEL (si pertinent):
{_to_json(relevant_realtime)}

AUTRES ALERTES/RECOMMANDATIONS EXISTANTES:
{_to_json(findings_slice)}
"""


def _groq_axis_analysis(
    axis: str,
    payload: dict[str, Any],
    realtime: dict[str, Any],
    db_stats: dict[str, Any],
    web_context: dict[str, Any],
    base_findings: list[AgentFinding],
) -> list[dict[str, str]]:
    if not os.getenv("GROQ_API_KEY"):
        return []
    model = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
    prompt = _axis_prompt(axis, payload, realtime, db_stats, web_context, base_findings)
    items = _groq_generate_json(prompt, model=model, temperature=0.35)
    for item in items:
        if not item.get("title"):
            item["title"] = f"Recommandation {axis}"
    return items


def _groq_strategic_synthesis(
    payload: dict[str, Any],
    base_findings: list[AgentFinding],
    db_stats: dict[str, Any],
    web_context: dict[str, Any],
) -> list[dict[str, str]]:
    if not os.getenv("GROQ_API_KEY"):
        return []
    model = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
    current_status = {
        "kpis": payload.get("kpis", {}),
        "top_findings": [{"axis": f.axis, "title": f.title, "priority": f.priority} for f in base_findings[-12:]],
        "db_signals": db_stats,
        "internet_benchmarks": web_context,
    }
    prompt = f"""Tu es un consultant stratégique senior en transformation universitaire.
Propose EXACTEMENT 3 recommandations transversales prioritaires (inter-axes), actionnables et mesurables.

Exigences:
- Chaque recommandation doit relier au moins 2 axes KPI.
- Chaque recommandation contient un KPI de suivi chiffré.
- Format JSON strict:
{{"recommendations":[{{"title":"...","details":"...","priority":"high|medium|low"}}]}}

État global:
{_to_json(current_status)}
"""

    items = _groq_generate_json(prompt, model=model, temperature=0.4)
    for item in items:
        if not item.get("title"):
            item["title"] = "Recommandation stratégique"
    return items


def _group_agents(findings: list[AgentFinding]) -> dict[str, list[dict[str, Any]]]:
    grouped: dict[str, list[dict[str, Any]]] = {}
    for finding in findings:
        grouped.setdefault(finding.agent, []).append(finding.__dict__)
    return grouped


def run_multi_agent_analysis(payload: dict[str, Any], realtime_energy: dict[str, Any], anomalies: list[dict[str, Any]], axis: str | None = None) -> dict[str, Any]:
    """Orchestrateur principal de l'analyse multi-agents DB + web + Groq."""
    infra_findings = infrastructure_agent(payload) if axis in (None, "infrastructure") else []
    energy_findings = energy_co2_agent(payload, realtime_energy) if axis in (None, "esg") else []
    iso_findings = iso_certification_agent(payload) if axis in (None, "iso") else []
    base_findings = infra_findings + energy_findings + iso_findings

    db_stats = _load_additional_db_stats()
    web_context = _get_external_benchmarks()

    groq_enabled = bool(os.getenv("GROQ_API_KEY"))
    axis_names = list(payload.get("kpis", {}).keys())
    axis_findings: list[AgentFinding] = []
    anomaly_interpretations: dict[str, str] = {}

    if groq_enabled:
        target_axes = [axis] if axis and axis in axis_names else axis_names
        for ax in target_axes:
            try:
                axis_recos = _groq_axis_analysis(
                    axis=ax,
                    payload=payload,
                    realtime=realtime_energy,
                    db_stats=db_stats.get(ax, {}),
                    web_context=web_context.get("benchmarks", {}).get(ax, []),
                    base_findings=base_findings + axis_findings,
                )
                for item in axis_recos:
                    axis_findings.append(
                        AgentFinding(
                            agent=f"{ax}_agent",
                            axis=ax,
                            title=item["title"],
                            details=item["details"],
                            priority=item.get("priority", "medium"),
                            source=f"groq_llm_{ax}_db_web",
                        )
                    )
                # Generate Anomaly Interpretation if anomalies exist
                ax_anomalies = [a for a in anomalies if a.get("axis") == ax]
                if ax_anomalies:
                    interpretation = _groq_anomaly_interpreter(ax, ax_anomalies)
                    if interpretation:
                        anomaly_interpretations[ax] = interpretation

                # Small delay to avoid rate limit
                time.sleep(1)
            except (json.JSONDecodeError, KeyError, TypeError, ValueError) as err:
                print(f"Groq axis analysis error ({axis}): {err}")

    strategic_findings: list[AgentFinding] = []
    if groq_enabled and axis in (None, "strategic", "esg"):
        try:
            strategic_recos = _groq_strategic_synthesis(payload, base_findings + axis_findings, db_stats, web_context)
            for item in strategic_recos:
                strategic_findings.append(
                    AgentFinding(
                        agent="esg_strategy_agent",
                        axis="strategic",
                        title=item["title"],
                        details=item["details"],
                        priority=item.get("priority", "high"),
                        source="groq_llm_strategic_db_web",
                    )
                )
        except (json.JSONDecodeError, KeyError, TypeError, ValueError) as err:
            print(f"Groq strategic synthesis error: {err}")

    all_findings = base_findings + axis_findings + strategic_findings
    all_findings.sort(key=lambda f: PRIORITY_ORDER.get(_normalize_priority(f.priority), 1))
    all_findings = all_findings[:36]

    merged_recommendations = [
        {
            "axis": f.axis,
            "title": f.title,
            "details": f.details,
            "priority": _normalize_priority(f.priority),
            "agent": f.agent,
            "source": f.source,
        }
        for f in all_findings
    ]

    axis_counts: dict[str, int] = {}
    for finding in all_findings:
        axis_counts[finding.axis] = axis_counts.get(finding.axis, 0) + 1

    if not groq_enabled:
        print("AVERTISSEMENT: GROQ_API_KEY non configurée - seules les règles de base sont appliquées")

    return {
        "agents": _group_agents(base_findings + axis_findings + strategic_findings),
        "merged_recommendations": merged_recommendations,
        "anomaly_interpretations": anomaly_interpretations,
        "meta": {
            "groq_enabled": groq_enabled,
            "mode": "groq_db_plus_web_multi_axis",
            "total_recommendations": len(all_findings),
            "rule_based_count": len(base_findings),
            "groq_enhanced_count": len(axis_findings) + len(strategic_findings),
            "axis_recommendation_counts": axis_counts,
            "internet_source": web_context.get("source"),
            "internet_country": web_context.get("country"),
            "db_context_axes": sorted(db_stats.keys()),
        },
    }


