from fastapi import APIRouter
from ..database import query
router = APIRouter()

@router.get("/kpi-summary")
def employment_kpi():
    return query("""
        SELECT k.*, f.faculty_name FROM kpi_employment_summary k
        JOIN dim_faculty f ON f.faculty_id=k.faculty_id
        ORDER BY k.survey_year DESC
    """)

@router.get("/outcomes")
def outcomes(limit: int = 50):
    return query(f"""
        SELECT o.survey_year, o.employed_within_6m, o.employed_within_12m,
               o.days_to_employment, o.employer_sector, o.employment_type,
               o.salary_range, o.is_field_related,
               s.full_name AS graduate_name
        FROM fact_employment_outcome o
        JOIN dim_graduate g ON g.graduate_id=o.graduate_id
        JOIN dim_student s ON s.student_id=g.student_id
        ORDER BY o.survey_year DESC LIMIT {limit}
    """)

@router.get("/partners")
def partners():
    return query("""
        SELECT partner_name, country, sector, is_international, is_active
        FROM dim_employer_partner ORDER BY partner_name
    """)
