from fastapi import APIRouter
from ..database import query

router = APIRouter()

@router.get("/kpi-summary")
def academic_kpi():
    return query("""
        SELECT k.*, f.faculty_name FROM kpi_academic_summary k
        JOIN dim_faculty f ON f.faculty_id = k.faculty_id
        ORDER BY k.academic_year DESC
    """)

@router.get("/grades")
def grades(limit: int = 100):
    return query(f"""
        SELECT g.*, s.full_name AS student_name, s.student_code,
               c.course_name, c.course_code
        FROM fact_grades g
        JOIN dim_student s ON s.student_id = g.student_id
        JOIN dim_course  c ON c.course_id  = g.course_id
        ORDER BY g.created_at DESC LIMIT {limit}
    """)

@router.get("/enrollment")
def enrollment():
    return query("""
        SELECT e.*, s.full_name, s.student_code, p.program_name
        FROM fact_enrollment e
        JOIN dim_student s ON s.student_id = e.student_id
        JOIN dim_program p ON p.program_id = e.program_id
        ORDER BY e.academic_year DESC
    """)

@router.get("/attendance-rate")
def attendance_rate():
    return query("""
        SELECT a.academic_year,
               ROUND(100.0*SUM(CASE WHEN a.status='present' THEN 1 ELSE 0 END)/COUNT(*),2) AS rate,
               COUNT(*) AS total_sessions
        FROM fact_attendance a GROUP BY a.academic_year ORDER BY a.academic_year
    """)

@router.get("/students")
def students():
    return query("""
        SELECT s.student_code, s.full_name, s.enrollment_status,
               s.cohort_year, p.program_name, p.degree_level
        FROM dim_student s JOIN dim_program p ON p.program_id=s.program_id
        ORDER BY s.cohort_year DESC
    """)
