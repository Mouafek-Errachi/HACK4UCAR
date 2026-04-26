from fastapi import APIRouter
from ..database import query

router = APIRouter()

@router.get("/kpi-summary")
def hr_kpi():
    return query("""
        SELECT k.*, f.faculty_name FROM kpi_hr_summary k
        JOIN dim_faculty f ON f.faculty_id = k.faculty_id
        ORDER BY k.academic_year DESC
    """)

@router.get("/staff")
def staff():
    return query("""
        SELECT s.staff_code, s.full_name, s.role_type, s.contract_type,
               s.hire_date, s.grade, s.is_active, d.dept_name
        FROM dim_staff s LEFT JOIN dim_department d ON d.department_id=s.department_id
        ORDER BY s.role_type, s.full_name
    """)

@router.get("/headcount")
def headcount():
    return query("""
        SELECT role_type, COUNT(*) AS count
        FROM dim_staff WHERE is_active=TRUE GROUP BY role_type
    """)

@router.get("/training")
def training(limit: int = 100):
    return query(f"""
        SELECT t.*, s.full_name, s.staff_code
        FROM fact_training t JOIN dim_staff s ON s.staff_id=t.staff_id
        ORDER BY t.completion_date DESC LIMIT {limit}
    """)

@router.get("/absenteeism")
def absenteeism():
    return query("""
        SELECT DATE_TRUNC('month', a.month)::DATE AS month,
               ROUND(AVG(a.absenteeism_rate),2) AS avg_rate
        FROM fact_attendance_hr a GROUP BY 1 ORDER BY 1
    """)
