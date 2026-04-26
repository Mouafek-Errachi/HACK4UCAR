from fastapi import APIRouter
from ..database import query
router = APIRouter()

@router.get("/kpi-summary")
def esg_kpi():
    return query("SELECT * FROM kpi_esg_summary ORDER BY year DESC")

@router.get("/energy")
def energy():
    return query("""
        SELECT DATE_TRUNC('month', e.month)::DATE AS month,
               SUM(e.electricity_kwh) AS electricity, SUM(e.solar_kwh) AS solar,
               SUM(e.total_kwh) AS total, SUM(e.co2_kg) AS co2
        FROM fact_energy e GROUP BY 1 ORDER BY 1
    """)

@router.get("/waste")
def waste():
    return query("""
        SELECT month, SUM(total_waste_kg) AS total,
               SUM(recycled_kg) AS recycled, SUM(composted_kg) AS composted
        FROM fact_waste GROUP BY month ORDER BY month
    """)

@router.get("/mobility")
def mobility():
    return query("""
        SELECT transport_mode, SUM(respondent_count) AS count,
               BOOL_AND(is_sustainable) AS sustainable
        FROM fact_mobility GROUP BY transport_mode, is_sustainable ORDER BY count DESC
    """)
