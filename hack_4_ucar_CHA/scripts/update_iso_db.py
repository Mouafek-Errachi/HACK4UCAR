import psycopg
import os

DATABASE_URL = os.environ.get("DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/faculty_kpi")

def update_db():
    conn = psycopg.connect(DATABASE_URL)
    cur = conn.cursor()
    
    # 1. Create table
    cur.execute("""
    CREATE TABLE IF NOT EXISTS kpi_iso_summary (
        summary_id            UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
        faculty_id            UUID        NOT NULL,
        academic_year         VARCHAR(20)  NOT NULL,
        iso_9001_progress     DECIMAL(5,2),
        iso_21001_progress    DECIMAL(5,2),
        iso_14001_progress    DECIMAL(5,2),
        iso_27001_progress    DECIMAL(5,2),
        steps_completed       INT,
        total_steps           INT,
        audit_score           DECIMAL(5,2),
        non_conformities      INT,
        computed_at           TIMESTAMP    NOT NULL DEFAULT NOW(),
        UNIQUE (faculty_id, academic_year)
    );
    """)
    
    # 2. Get a faculty ID
    cur.execute("SELECT faculty_id FROM dim_faculty LIMIT 1;")
    res = cur.fetchone()
    if not res:
        print("No faculty found")
        return
    faculty_id = res[0]
    
    # 3. Insert mock data
    cur.execute("""
    INSERT INTO kpi_iso_summary 
    (faculty_id, academic_year, iso_9001_progress, iso_21001_progress, iso_14001_progress, iso_27001_progress, steps_completed, total_steps, audit_score, non_conformities)
    VALUES 
    (%s, '2023-2024', 45.0, 30.0, 15.0, 10.0, 12, 40, 65.5, 8),
    (%s, '2024-2025', 85.0, 65.0, 45.0, 35.0, 28, 40, 88.0, 2)
    ON CONFLICT (faculty_id, academic_year) DO NOTHING;
    """, (faculty_id, faculty_id))
    
    conn.commit()
    cur.close()
    conn.close()
    print("Database updated with ISO Certification table and data.")

if __name__ == "__main__":
    update_db()
