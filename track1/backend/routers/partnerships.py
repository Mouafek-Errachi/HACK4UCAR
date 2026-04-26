from fastapi import APIRouter
from ..database import query
router = APIRouter()

@router.get("/kpi-summary")
def partnership_kpi():
    return query("""
        SELECT k.*, f.faculty_name FROM kpi_partnership_summary k
        JOIN dim_faculty f ON f.faculty_id=k.faculty_id ORDER BY k.academic_year DESC
    """)

@router.get("/agreements")
def agreements():
    return query("""
        SELECT a.agreement_type, a.start_date, a.end_date, a.status, a.domains_covered,
               p.institution_name, p.country, p.institution_type
        FROM fact_agreement a JOIN dim_partner_institution p ON p.partner_id=a.partner_id
        ORDER BY a.start_date DESC
    """)

@router.get("/mobility")
def mobility():
    return query("""
        SELECT m.direction, m.academic_year, m.status, m.duration_weeks,
               s.full_name AS student_name, p.institution_name, p.country
        FROM fact_student_mobility m
        JOIN dim_student s ON s.student_id=m.student_id
        JOIN dim_partner_institution p ON p.partner_id=m.partner_id
        ORDER BY m.academic_year DESC
    """)

@router.get("/networks")
def networks():
    return query("SELECT * FROM fact_academic_network WHERE is_active=TRUE")
