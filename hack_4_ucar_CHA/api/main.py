from __future__ import annotations

from datetime import datetime, timezone

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.services.agent_service import run_multi_agent_analysis
from src.services.insight_service import generate_insights
from src.services.kpi_service import load_kpi_payload, load_realtime_energy

app = FastAPI(title="HACK4UCAR KPI API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.get("/insights")
def insights() -> dict:
    payload = load_kpi_payload()
    insights_data = generate_insights(payload)
    agent_data = {
        "merged_recommendations": [],
        "anomaly_interpretations": {},
        "meta": {
            "mode": "pending",
            "rule_based_count": len(insights_data["recommendations"]),
            "groq_enhanced_count": 0,
            "groq_enabled": True
        }
    }
    return {
        "scope": "university",
        "kpis": payload["kpis"],
        "trends": payload["trends"],
        "axis_details": payload["axis_details"],
        "predictions": insights_data["predictions"],
        "anomalies": insights_data["anomalies"],
        "recommendations": insights_data["recommendations"],
        "agent_analysis": agent_data,
        "generated_at": datetime.now(timezone.utc).isoformat(),
    }


@app.get("/realtime/energy")
def realtime_energy() -> dict:
    return load_realtime_energy()


@app.get("/report/summary")
def get_report_summary(axis: str) -> dict:
    from src.services.agent_service import generate_report_multi_agent
    payload = load_kpi_payload()
    summary = generate_report_multi_agent(payload, axis)
    return {"summary": summary}


@app.get("/ranking")
def get_ranking() -> dict:
    from src.services.ranking_service import calculate_university_rank
    payload = load_kpi_payload()
    return calculate_university_rank(payload)


@app.get("/recommendations/generate")
def generate_recommendations(axis: str | None = None) -> dict:
    """Generate new recommendations on demand."""
    payload = load_kpi_payload()
    insights_data = generate_insights(payload)
    realtime = load_realtime_energy()
    agent_data = run_multi_agent_analysis(payload, realtime, anomalies=insights_data["anomalies"], axis=axis)
    merged_recommendations = insights_data["recommendations"] + agent_data["merged_recommendations"]
    return {
        "recommendations": merged_recommendations,
        "agent_analysis": agent_data,
        "generated_at": datetime.now(timezone.utc).isoformat(),
    }

