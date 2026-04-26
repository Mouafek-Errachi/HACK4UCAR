from fastapi import APIRouter
from ..database import query
router = APIRouter()

@router.get("/kpi-summary")
def infra_kpi():
    return query("SELECT * FROM kpi_infra_summary ORDER BY semester DESC")

@router.get("/rooms")
def rooms():
    return query("""
        SELECT r.room_code, r.room_type, r.capacity, r.floor,
               r.has_projector, r.has_ac, r.is_accessible, r.is_active,
               f.name AS facility_name
        FROM dim_room r JOIN dim_facility f ON f.facility_id=r.facility_id
        ORDER BY r.room_type
    """)

@router.get("/equipment")
def equipment():
    return query("""
        SELECT equipment_type, condition,
               COUNT(*) AS count,
               SUM(CASE WHEN is_available THEN 1 ELSE 0 END) AS available
        FROM fact_it_equipment GROUP BY equipment_type, condition
        ORDER BY equipment_type
    """)

@router.get("/maintenance")
def maintenance():
    return query("""
        SELECT work_type, status, COUNT(*) AS count,
               SUM(budget_allocated) AS budget_allocated, SUM(budget_spent) AS budget_spent
        FROM fact_maintenance_work GROUP BY work_type, status
    """)
