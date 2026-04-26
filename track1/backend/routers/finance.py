from fastapi import APIRouter
from ..database import query

router = APIRouter()

@router.get("/kpi-summary")
def finance_kpi():
    return query("""
        SELECT k.*, f.faculty_name FROM kpi_finance_summary k
        JOIN dim_faculty f ON f.faculty_id=k.faculty_id ORDER BY k.fiscal_year DESC
    """)

@router.get("/budget")
def budget():
    return query("""
        SELECT b.fiscal_year, b.allocated_amount, b.consumed_amount, b.execution_rate,
               d.dept_name, c.category_name, c.type AS category_type
        FROM fact_budget b
        JOIN dim_department d ON d.department_id=b.department_id
        JOIN dim_budget_category c ON c.category_id=b.category_id
        ORDER BY b.fiscal_year DESC
    """)

@router.get("/by-department")
def budget_by_dept():
    return query("""
        SELECT d.dept_name,
               SUM(b.allocated_amount) AS total_allocated,
               SUM(b.consumed_amount)  AS total_consumed,
               ROUND(100.0*SUM(b.consumed_amount)/NULLIF(SUM(b.allocated_amount),0),2) AS rate
        FROM fact_budget b JOIN dim_department d ON d.department_id=b.department_id
        GROUP BY d.dept_name ORDER BY total_allocated DESC
    """)
