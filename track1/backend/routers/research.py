from fastapi import APIRouter
from ..database import query

router = APIRouter()

@router.get("/kpi-summary")
def research_kpi():
    return query("""
        SELECT k.*, f.faculty_name FROM kpi_research_summary k
        JOIN dim_faculty f ON f.faculty_id=k.faculty_id ORDER BY k.year DESC
    """)

@router.get("/publications")
def publications(limit: int = 50):
    return query(f"""
        SELECT p.title, p.pub_type, p.publication_year, p.journal_or_venue,
               p.is_international, p.citation_count, p.indexed_in,
               s.full_name AS researcher_name
        FROM fact_publication p
        JOIN dim_researcher r ON r.researcher_id=p.researcher_id
        JOIN dim_staff s ON s.staff_id=r.staff_id
        ORDER BY p.publication_year DESC LIMIT {limit}
    """)

@router.get("/projects")
def projects():
    return query("""
        SELECT title, status, start_date, end_date,
               funding_amount, funding_type, is_international
        FROM fact_research_project ORDER BY start_date DESC
    """)

@router.get("/by-year")
def pubs_by_year():
    return query("""
        SELECT publication_year, COUNT(*) AS count,
               SUM(CASE WHEN is_international THEN 1 ELSE 0 END) AS intl_count
        FROM fact_publication GROUP BY publication_year ORDER BY publication_year
    """)
