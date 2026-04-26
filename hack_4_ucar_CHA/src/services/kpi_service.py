from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Literal

import os
import json
import redis
import pandas as pd

from src.db import execute, fetch_df

# Set up redis client
REDIS_URL = os.environ.get("REDIS_URL", "redis://localhost:6379/0")
try:
    redis_client = redis.from_url(REDIS_URL, decode_responses=True)
except Exception:
    redis_client = None

AggMode = Literal["sum", "mean", "weighted"]


@dataclass(frozen=True)
class MetricConfig:
    key: str
    label: str
    aggregation: AggMode
    unit: str = ""
    weight_key: str | None = None


@dataclass(frozen=True)
class ChartGroup:
    title: str
    metrics: tuple[str, ...]
    chart_type: Literal["line", "area", "bar", "composed"]


@dataclass(frozen=True)
class AxisConfig:
    name: str
    label: str
    table: str
    period_column: str
    primary_metric: str
    metrics: tuple[MetricConfig, ...]
    chart_groups: tuple[ChartGroup, ...]


AXES: tuple[AxisConfig, ...] = (
    AxisConfig(
        name="academic",
        label="Academic",
        table="kpi_academic_summary",
        period_column="academic_year",
        primary_metric="success_rate",
        metrics=(
            MetricConfig("total_students", "Students Enrolled", "sum"),
            MetricConfig("success_rate", "Success Rate", "weighted", "%", "total_students"),
            MetricConfig("attendance_rate", "Attendance Rate", "weighted", "%", "total_students"),
            MetricConfig("dropout_rate", "Dropout Rate", "weighted", "%", "total_students"),
            MetricConfig("repetition_rate", "Repetition Rate", "weighted", "%", "total_students"),
            MetricConfig("avg_grade", "Average Grade", "weighted", "", "total_students"),
            MetricConfig("progression_rate", "Progression Rate", "weighted", "%", "total_students"),
        ),
        chart_groups=(
            ChartGroup("Student Volume", ("total_students",), "bar"),
            ChartGroup("Success vs Attendance", ("success_rate", "attendance_rate"), "line"),
            ChartGroup("Dropout vs Repetition", ("dropout_rate", "repetition_rate"), "line"),
        ),
    ),
    AxisConfig(
        name="employment",
        label="Employment",
        table="kpi_employment_summary",
        period_column="survey_year",
        primary_metric="employability_rate",
        metrics=(
            MetricConfig("total_graduates", "Graduates Surveyed", "sum"),
            MetricConfig("employability_rate", "Employability Rate", "weighted", "%", "total_graduates"),
            MetricConfig("avg_days_to_hire", "Average Days to Hire", "weighted", "days", "total_graduates"),
            MetricConfig("field_match_rate", "Field Match Rate", "weighted", "%", "total_graduates"),
            MetricConfig("national_partner_rate", "National Partner Rate", "mean", "%"),
            MetricConfig("intl_partner_rate", "International Partner Rate", "mean", "%"),
        ),
        chart_groups=(
            ChartGroup("Employability Performance", ("employability_rate", "field_match_rate"), "line"),
            ChartGroup("Hiring Delay", ("avg_days_to_hire",), "area"),
            ChartGroup("Graduate Sample Size", ("total_graduates",), "bar"),
        ),
    ),
    AxisConfig(
        name="finance",
        label="Finance",
        table="kpi_finance_summary",
        period_column="fiscal_year",
        primary_metric="execution_rate",
        metrics=(
            MetricConfig("total_allocated", "Allocated Budget", "sum", "TND"),
            MetricConfig("total_consumed", "Consumed Budget", "sum", "TND"),
            MetricConfig("execution_rate", "Execution Rate", "weighted", "%", "total_allocated"),
            MetricConfig("cost_per_student", "Cost Per Student", "weighted", "TND", "total_consumed"),
        ),
        chart_groups=(
            ChartGroup("Budget Allocation vs Consumption", ("total_allocated", "total_consumed"), "composed"),
            ChartGroup("Budget Efficiency", ("execution_rate",), "line"),
            ChartGroup("Cost per Student", ("cost_per_student",), "area"),
        ),
    ),
    AxisConfig(
        name="esg",
        label="ESG",
        table="kpi_esg_summary",
        period_column="year",
        primary_metric="total_energy_kwh",
        metrics=(
            MetricConfig("total_energy_kwh", "Energy Consumption", "sum", "kWh"),
            MetricConfig("total_co2_kg", "Carbon Emissions", "sum", "kg"),
            MetricConfig("recycling_rate", "Recycling Rate", "mean", "%"),
            MetricConfig("green_commute_pct", "Green Mobility", "mean", "%"),
            MetricConfig("accessibility_index", "Accessibility Index", "mean", "/10"),
        ),
        chart_groups=(
            ChartGroup("Energy & Carbon", ("total_energy_kwh", "total_co2_kg"), "line"),
            ChartGroup("Circularity & Mobility", ("recycling_rate", "green_commute_pct"), "line"),
            ChartGroup("Accessibility", ("accessibility_index",), "area"),
        ),
    ),
    AxisConfig(
        name="hr",
        label="Human Resources",
        table="kpi_hr_summary",
        period_column="academic_year",
        primary_metric="absenteeism_rate",
        metrics=(
            MetricConfig("teaching_headcount", "Teaching Staff", "sum"),
            MetricConfig("admin_headcount", "Administrative Staff", "sum"),
            MetricConfig("total_headcount", "Total Staff", "sum"),
            MetricConfig("absenteeism_rate", "Absenteeism Rate", "weighted", "%", "total_headcount"),
            MetricConfig("avg_training_hrs", "Training Hours", "weighted", "hours", "total_headcount"),
            MetricConfig("avg_teaching_load_hrs", "Teaching Load", "weighted", "hours", "teaching_headcount"),
            MetricConfig("turnover_rate", "Turnover Rate", "weighted", "%", "total_headcount"),
        ),
        chart_groups=(
            ChartGroup("Staff Composition", ("teaching_headcount", "admin_headcount"), "bar"),
            ChartGroup("HR Stability", ("absenteeism_rate", "turnover_rate"), "line"),
            ChartGroup("Capability Building", ("avg_training_hrs", "avg_teaching_load_hrs"), "line"),
        ),
    ),
    AxisConfig(
        name="research",
        label="Research",
        table="kpi_research_summary",
        period_column="year",
        primary_metric="publication_count",
        metrics=(
            MetricConfig("publication_count", "Publications", "sum"),
            MetricConfig("intl_pub_count", "International Publications", "sum"),
            MetricConfig("active_projects", "Active Projects", "sum"),
            MetricConfig("total_funding", "Research Funding", "sum", "TND"),
            MetricConfig("patents_filed", "Patents Filed", "sum"),
            MetricConfig("academic_partners", "Academic Partners", "sum"),
        ),
        chart_groups=(
            ChartGroup("Publication Output", ("publication_count", "intl_pub_count"), "bar"),
            ChartGroup("Projects & Funding", ("active_projects", "total_funding"), "composed"),
            ChartGroup("Innovation & Network", ("patents_filed", "academic_partners"), "line"),
        ),
    ),
    AxisConfig(
        name="infrastructure",
        label="Infrastructure",
        table="kpi_infra_summary",
        period_column="semester",
        primary_metric="occupancy_rate",
        metrics=(
            MetricConfig("occupancy_rate", "Room Occupancy", "mean", "%"),
            MetricConfig("it_availability_rate", "IT Availability", "mean", "%"),
            MetricConfig("equipment_condition_good_pct", "Equipment in Good Condition", "mean", "%"),
            MetricConfig("active_works", "Active Works", "sum"),
            MetricConfig("maintenance_backlog", "Maintenance Backlog", "sum"),
        ),
        chart_groups=(
            ChartGroup("Campus Utilization", ("occupancy_rate", "it_availability_rate"), "line"),
            ChartGroup("Asset Health", ("equipment_condition_good_pct",), "area"),
            ChartGroup("Maintenance Pressure", ("active_works", "maintenance_backlog"), "bar"),
        ),
    ),
    AxisConfig(
        name="partnership",
        label="Partnerships",
        table="kpi_partnership_summary",
        period_column="academic_year",
        primary_metric="active_agreements",
        metrics=(
            MetricConfig("active_agreements", "Active Agreements", "sum"),
            MetricConfig("students_outgoing", "Outgoing Students", "sum"),
            MetricConfig("students_incoming", "Incoming Students", "sum"),
            MetricConfig("intl_projects", "International Projects", "sum"),
            MetricConfig("network_size", "Network Size", "sum"),
        ),
        chart_groups=(
            ChartGroup("Mobility Flows", ("students_outgoing", "students_incoming"), "bar"),
            ChartGroup("International Reach", ("active_agreements", "intl_projects"), "line"),
            ChartGroup("Network Growth", ("network_size",), "area"),
        ),
    ),
    AxisConfig(
        name="iso",
        label="ISO Certification",
        table="kpi_iso_summary",
        period_column="academic_year",
        primary_metric="iso_9001_progress",
        metrics=(
            MetricConfig("iso_9001_progress", "ISO 9001 (Qualité)", "mean", "%"),
            MetricConfig("iso_21001_progress", "ISO 21001 (Éducation)", "mean", "%"),
            MetricConfig("iso_14001_progress", "ISO 14001 (Environnement)", "mean", "%"),
            MetricConfig("iso_27001_progress", "ISO 27001 (Sécurité)", "mean", "%"),
            MetricConfig("steps_completed", "Étapes Complétées", "sum"),
            MetricConfig("audit_score", "Score Audit", "mean"),
            MetricConfig("non_conformities", "Non-conformités", "sum"),
        ),
        chart_groups=(
            ChartGroup("Certification Progress", ("iso_9001_progress", "iso_21001_progress", "iso_14001_progress", "iso_27001_progress"), "line"),
            ChartGroup("Implementation Steps", ("steps_completed",), "bar"),
            ChartGroup("Compliance & Quality", ("audit_score", "non_conformities"), "composed"),
        ),
    ),
)

_META_COLUMNS = {"summary_id", "faculty_id", "computed_at"}


def _safe_delta(current: float, previous: float | None) -> float | None:
    if previous in (None, 0):
        return None
    return float(round(((current - previous) / abs(previous)) * 100, 2))


def _to_float(value: Any) -> float | None:
    if value is None or pd.isna(value):
        return None
    return float(round(float(value), 2))


def _aggregate_metric(period_df: pd.DataFrame, metric: MetricConfig) -> float | None:
    if metric.key not in period_df.columns:
        return None
    series = pd.to_numeric(period_df[metric.key], errors="coerce").dropna()
    if series.empty:
        return None
    if metric.aggregation == "sum":
        return _to_float(series.sum())
    if metric.aggregation == "mean":
        return _to_float(series.mean())
    if metric.weight_key and metric.weight_key in period_df.columns:
        weights = pd.to_numeric(period_df[metric.weight_key], errors="coerce")
        weighted = pd.DataFrame({"value": series, "weight": weights}).dropna()
        if not weighted.empty and weighted["weight"].sum() > 0:
            return _to_float((weighted["value"] * weighted["weight"]).sum() / weighted["weight"].sum())
    return _to_float(series.mean())


def _build_axis_payload(config: AxisConfig) -> tuple[dict[str, Any], dict[str, Any], list[dict[str, Any]]]:
    df = fetch_df(f"SELECT * FROM {config.table}")
    base_axis = {
        "name": config.name,
        "label": config.label,
        "period_column": config.period_column,
        "metrics": [],
        "series": [],
        "latest_period": None,
        "chart_groups": [],
    }
    if df.empty or config.period_column not in df.columns:
        return {}, base_axis, []

    grouped = []
    for period, period_df in df.groupby(config.period_column):
        record: dict[str, Any] = {"period": str(period)}
        for metric in config.metrics:
            value = _aggregate_metric(period_df, metric)
            if value is not None:
                record[metric.key] = value
        grouped.append(record)
    grouped.sort(key=lambda x: x["period"])

    if not grouped:
        return {}, base_axis, []

    latest = grouped[-1]
    previous = grouped[-2] if len(grouped) > 1 else {}

    metric_cards = []
    latest_kpis: dict[str, Any] = {}
    available_keys = set(latest.keys()) - {"period"}
    for metric in config.metrics:
        if metric.key not in available_keys:
            continue
        current_value = latest[metric.key]
        prev_value = previous.get(metric.key)
        latest_kpis[metric.key] = current_value
        metric_cards.append(
            {
                "key": metric.key,
                "label": metric.label,
                "unit": metric.unit,
                "latest": current_value,
                "previous": prev_value,
                "delta_pct": _safe_delta(current_value, prev_value),
            }
        )

    chart_groups = []
    for group in config.chart_groups:
        group_metrics = [
            {"key": metric.key, "label": metric.label, "unit": metric.unit}
            for metric in config.metrics
            if metric.key in group.metrics and metric.key in available_keys
        ]
        if group_metrics:
            chart_groups.append(
                {
                    "title": group.title,
                    "chart_type": group.chart_type,
                    "metrics": group_metrics,
                }
            )

    primary_series = [
        {"period": row["period"], "value": row[config.primary_metric]}
        for row in grouped
        if config.primary_metric in row
    ]

    axis_payload = {
        **base_axis,
        "metrics": metric_cards,
        "series": grouped[-40:],
        "latest_period": latest["period"],
        "chart_groups": chart_groups,
    }
    return latest_kpis, axis_payload, primary_series[-20:]


def ensure_realtime_energy_table() -> None:
    execute(
        """
        CREATE TABLE IF NOT EXISTS kpi_energy_realtime (
            event_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            faculty_id UUID NOT NULL REFERENCES dim_faculty(faculty_id) ON DELETE CASCADE,
            recorded_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
            energy_kwh DECIMAL(10,3) NOT NULL,
            co2_kg DECIMAL(10,3) NOT NULL,
            temperature_c DECIMAL(5,2),
            occupancy_pct DECIMAL(5,2)
        );
        CREATE INDEX IF NOT EXISTS idx_kpi_energy_rt_time ON kpi_energy_realtime(recorded_at);
        CREATE INDEX IF NOT EXISTS idx_kpi_energy_rt_faculty ON kpi_energy_realtime(faculty_id);
        """
    )


def load_realtime_energy(window_minutes: int = 180) -> dict[str, Any]:
    ensure_realtime_energy_table()
    series_df = fetch_df(
        """
        SELECT
            TO_CHAR(DATE_TRUNC('minute', recorded_at), 'YYYY-MM-DD HH24:MI') AS period,
            ROUND(SUM(energy_kwh)::numeric, 3) AS energy_kwh,
            ROUND(SUM(co2_kg)::numeric, 3) AS co2_kg,
            ROUND(AVG(temperature_c)::numeric, 2) AS temperature_c,
            ROUND(AVG(occupancy_pct)::numeric, 2) AS occupancy_pct
        FROM kpi_energy_realtime
        WHERE recorded_at >= NOW() - MAKE_INTERVAL(mins => %s)
        GROUP BY 1
        ORDER BY 1
        """,
        params=(window_minutes,),
    )
    if series_df.empty:
        return {"series": [], "window_minutes": window_minutes}
    return {
        "window_minutes": window_minutes,
        "series": series_df.to_dict(orient="records"),
    }


def load_kpi_payload() -> dict[str, Any]:
    cache_key = "kpi_payload_cache"
    if redis_client:
        try:
            cached_data = redis_client.get(cache_key)
            if cached_data:
                return json.loads(cached_data)
        except Exception as e:
            print(f"Redis cache read error: {e}")

    kpis: dict[str, Any] = {}
    axis_details: dict[str, Any] = {}
    trends: dict[str, Any] = {}

    for axis in AXES:
        axis_kpis, axis_payload, axis_trend = _build_axis_payload(axis)
        kpis[axis.name] = axis_kpis
        axis_details[axis.name] = axis_payload
        trends[axis.name] = axis_trend

    result = {"kpis": kpis, "trends": trends, "axis_details": axis_details}
    
    if redis_client:
        try:
            # Cache for 5 minutes (300 seconds)
            redis_client.setex(cache_key, 300, json.dumps(result))
        except Exception as e:
            print(f"Redis cache write error: {e}")

    return result
