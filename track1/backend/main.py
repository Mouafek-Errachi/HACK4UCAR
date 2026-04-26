from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from backend.routers import academic, hr, finance, research, esg, infrastructure, employment, partnerships, ingest

app = FastAPI(
    title="University KPI API",
    description="Multi-domain KPI data for Tunisian university intelligence system",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(academic.router,       prefix="/api/academic",        tags=["Academic"])
app.include_router(hr.router,             prefix="/api/hr",              tags=["HR"])
app.include_router(finance.router,        prefix="/api/finance",         tags=["Finance"])
app.include_router(research.router,       prefix="/api/research",        tags=["Research"])
app.include_router(esg.router,            prefix="/api/esg",             tags=["ESG"])
app.include_router(infrastructure.router, prefix="/api/infrastructure",  tags=["Infrastructure"])
app.include_router(employment.router,     prefix="/api/employment",      tags=["Employment"])
app.include_router(partnerships.router,   prefix="/api/partnerships",    tags=["Partnerships"])
app.include_router(ingest.router,        prefix="/api/ingest",         tags=["Data Ingestion"])
@app.get("/health")
def health():
    return {"status": "ok", "service": "University KPI API"}

@app.get("/api/faculty")
def list_faculties():
    from .database import query
    return query("SELECT faculty_id, faculty_name, dean_name, city, country FROM dim_faculty")

@app.get("/api/overview")
def overview():
    from .database import query
    counts = {}
    for tbl in ["dim_student","dim_staff","fact_grades","fact_enrollment",
                "fact_publication","fact_budget"]:
        try:
            r = query(f"SELECT COUNT(*) AS n FROM {tbl}")
            counts[tbl] = r[0]["n"]
        except Exception:
            counts[tbl] = 0
    return counts
