import os
import uuid
import random
from datetime import date, timedelta, datetime
from dotenv import load_dotenv
from sqlalchemy import create_engine, text

# Load environment variables
load_dotenv()

DB_URL = f"postgresql://{os.getenv('DB_USER')}:{os.getenv('DB_PASSWORD')}@{os.getenv('DB_HOST')}:{os.getenv('DB_PORT')}/{os.getenv('DB_NAME')}"
engine = create_engine(DB_URL)

def seed():
    print("Starting Total Database Seeding for Carthage University (42 Tables)...")
    
    with engine.begin() as conn:
        # 0. Clean ALL tables in correct dependency order
        tables_to_clear = [
            "kpi_academic_summary", "kpi_employment_summary", "kpi_finance_summary", 
            "kpi_esg_summary", "kpi_hr_summary", "kpi_research_summary", 
            "kpi_infra_summary", "kpi_partnership_summary",
            "fact_student_mobility", "fact_intl_project", "fact_academic_network",
            "fact_agreement", "dim_partner_institution",
            "fact_attendance", "fact_grades", "fact_enrollment", 
            "fact_employment_outcome", "fact_expenditure", "fact_budget",
            "fact_energy", "fact_waste", "fact_mobility",
            "fact_attendance_hr", "fact_training", "fact_teaching_load",
            "fact_publication", "fact_research_project", "fact_patent",
            "fact_academic_partnership_research", "fact_room_usage",
            "fact_it_equipment", "fact_maintenance_work",
            "dim_student", "dim_graduate", "dim_employer_partner",
            "dim_researcher", "dim_staff", "dim_room", "dim_facility",
            "dim_course", "dim_program", "dim_department", "dim_faculty",
            "dim_academic_year", "dim_budget_category"
        ]
        for t in tables_to_clear:
            conn.execute(text(f"TRUNCATE {t} CASCADE;"))
        
        # 1. Global Dimensions
        years = [
            {"label": "2023-2024", "start": date(2023,9,1), "end": date(2024,6,30), "curr": False},
            {"label": "2024-2025", "start": date(2024,9,1), "end": date(2025,6,30), "curr": True},
        ]
        for y in years:
            conn.execute(text("INSERT INTO dim_academic_year (label, start_date, end_date, is_current) VALUES (:label, :start, :end, :curr)"), y)
        
        cat_data = [
            ("Salaires", "personnel"), ("Equipements IT", "capital"), ("Labo", "operational"),
            ("Recherche", "research"), ("Batiment", "infrastructure"), ("Mission", "other")
        ]
        cat_ids = [conn.execute(text("INSERT INTO dim_budget_category (category_name, type) VALUES (:n, :t) RETURNING category_id"), {"n":n, "t":t}).fetchone()[0] for n,t in cat_data]

        fac_data = [
            ("EPT", "Prof. Ahmed Fekih", 1991, "La Marsa"),
            ("FSB", "Prof. Salwa Jameleddine", 1990, "Bizerte"),
            ("ENSTAB", "Prof. Moez Chafra", 2014, "Borj Cedria"),
        ]
        fac_ids = [conn.execute(text("INSERT INTO dim_faculty (faculty_name, dean_name, established_year, city) VALUES (:n, :d, :e, :c) RETURNING faculty_id"), {"n":n, "d":d, "e":e, "c":c}).fetchone()[0] for n,d,e,c in fac_data]

        partner_inst_ids = [conn.execute(text("INSERT INTO dim_partner_institution (institution_name, country, institution_type) VALUES (:n, :c, :t) RETURNING partner_id"), {"n":f"Univ {i}", "c":random.choice(["France","Canada","Germany"]), "t":'university'}).fetchone()[0] for i in range(5)]

        # 2. Domain Entities
        for f_idx, f_id in enumerate(fac_ids):
            # Depts
            dept_ids = [conn.execute(text("INSERT INTO dim_department (faculty_id, dept_name) VALUES (:f, :n) RETURNING department_id"), {"f":f_id, "n":d}).fetchone()[0] for d in ["IT", "Math", "Phys", "Industrial"]]
            
            # Staff & Researchers
            for i in range(10):
                s_id = conn.execute(text("INSERT INTO dim_staff (faculty_id, department_id, staff_code, full_name, role_type, contract_type, hire_date) VALUES (:f, :d, :c, :n, :r, :ct, :h) RETURNING staff_id"), 
                    {"f":f_id, "d":random.choice(dept_ids), "c":f"S-{f_idx}-{i}", "n":f"Prof {i}", "r":random.choice(['teaching','research','administrative']), "ct":'permanent', "h":date(2015,1,1)}).fetchone()[0]


                
                # HR Facts
                conn.execute(text("INSERT INTO fact_attendance_hr (staff_id, month, working_days, days_present, days_absent) VALUES (:s, :m, 22, 21, 1)"), {"s":s_id, "m":date(2024,11,1)})
                conn.execute(text("INSERT INTO fact_training (staff_id, training_name, type, hours, completion_date, academic_year) VALUES (:s, 'AI Training', 'digital', 10, :d, '2024-2025')"), {"s":s_id, "d":date(2024,10,15)})
                conn.execute(text("INSERT INTO fact_teaching_load (staff_id, academic_year, semester, hours_per_week) VALUES (:s, '2024-2025', 'S1', 12)"), {"s":s_id})

                if i < 5:
                    r_id = conn.execute(text("INSERT INTO dim_researcher (staff_id, h_index, research_domain) VALUES (:s, :h, :d) RETURNING researcher_id"), {"s":s_id, "h":random.randint(5,25), "d":"AI"}).fetchone()[0]
                    conn.execute(text("INSERT INTO fact_publication (researcher_id, faculty_id, title, pub_type, publication_year) VALUES (:r, :f, :t, 'journal_article', 2024)"), {"r":r_id, "f":f_id, "t":f"Pub {i}"})
                    proj_id = conn.execute(text("INSERT INTO fact_research_project (faculty_id, title, status, start_date, funding_amount, lead_researcher_id) VALUES (:f, :t, 'active', :s, :a, :r) RETURNING project_id"), {"f":f_id, "t":f"Project {i}", "s":date(2023,1,1), "a":50000, "r":r_id}).fetchone()[0]
                    conn.execute(text("INSERT INTO fact_academic_partnership_research (project_id, partner_name, is_international) VALUES (:p, 'CNRS', true)"), {"p":proj_id})
                    if i % 2 == 0:
                        conn.execute(text("INSERT INTO fact_patent (researcher_id, faculty_id, title, filing_date, status) VALUES (:r, :f, :t, :d, 'granted')"), {"r":r_id, "f":f_id, "t":f"Patent {i}", "d":date(2023,6,1)})

            # Programs & Students
            p_ids = [conn.execute(text("INSERT INTO dim_program (faculty_id, program_name, degree_level, duration_years) VALUES (:f, :n, :l, 3) RETURNING program_id"), {"f":f_id, "n":n, "l":'Ingénieur'}).fetchone()[0] for n in ["Computer Eng", "Data Science"]]
            for p_id in p_ids:
                c_ids = [conn.execute(text("INSERT INTO dim_course (program_id, course_code, course_name, credits, semester) VALUES (:p, :c, :n, 5, 1) RETURNING course_id"), {"p":p_id, "c":f"C-{str(p_id)[:4]}-{j}", "n":f"Course {j}"}).fetchone()[0] for j in range(2)]

                for i in range(10):
                    st_id = conn.execute(text("INSERT INTO dim_student (faculty_id, program_id, student_code, full_name, cohort_year) VALUES (:f, :p, :c, :n, 2022) RETURNING student_id"), {"f":f_id, "p":p_id, "c":f"ST-{f_idx}-{str(p_id)[:2]}-{i}", "n":f"Student {i}"}).fetchone()[0]

                    conn.execute(text("INSERT INTO fact_enrollment (student_id, program_id, academic_year, status) VALUES (:s, :p, '2024-2025', 'enrolled')"), {"s":st_id, "p":p_id})
                    for c_id in c_ids:
                        conn.execute(text("INSERT INTO fact_attendance (student_id, course_id, session_date, status, academic_year) VALUES (:s, :c, :d, 'present', '2024-2025')"), {"s":st_id, "c":c_id, "d":date(2024,11,1)})
                        conn.execute(text("INSERT INTO fact_grades (student_id, course_id, semester, academic_year, final_score, is_pass) VALUES (:s, :c, 'S1', '2024-2025', 14, true)"), {"s":st_id, "c":c_id})
                    
                    if i < 3:
                        g_id = conn.execute(text("INSERT INTO dim_graduate (student_id, graduation_year, program_id, final_gpa) VALUES (:s, 2024, :p, 15.5) RETURNING graduate_id"), {"s":st_id, "p":p_id}).fetchone()[0]
                        conn.execute(text("INSERT INTO fact_employment_outcome (graduate_id, survey_year, employed_within_6m, days_to_employment, employment_type) VALUES (:g, 2024, true, 45, 'permanent')"), {"g":g_id})

            # Finance, ESG, Infra
            for d_id in dept_ids:
                for ct_id in cat_ids:
                    conn.execute(text("INSERT INTO fact_budget (faculty_id, department_id, category_id, fiscal_year, allocated_amount, consumed_amount) VALUES (:f, :d, :c, 2024, 50000, 42000)"), {"f":f_id, "d":d_id, "c":ct_id})
                    conn.execute(text("INSERT INTO fact_expenditure (faculty_id, department_id, category_id, amount, expense_date, fiscal_year) VALUES (:f, :d, :c, 500, :dt, 2024)"), {"f":f_id, "d":d_id, "c":ct_id, "dt":date(2024,11,10)})

            fa_id = conn.execute(text("INSERT INTO dim_facility (faculty_id, name, type, area_sqm, accessibility_score) VALUES (:f, 'Building A', 'building', 2000, 9) RETURNING facility_id"), {"f":f_id}).fetchone()[0]
            conn.execute(text("INSERT INTO fact_energy (facility_id, month, electricity_kwh, co2_kg) VALUES (:f, :m, 1200, 800)"), {"f":fa_id, "m":date(2024,11,1)})
            conn.execute(text("INSERT INTO fact_waste (facility_id, month, total_waste_kg, recycled_kg) VALUES (:f, :m, 100, 40)"), {"f":fa_id, "m":date(2024,11,1)})
            conn.execute(text("INSERT INTO fact_mobility (faculty_id, survey_year, respondent_type, transport_mode, respondent_count) VALUES (:f, 2024, 'student', 'bus', 150)"), {"f":f_id})
            
            rm_id = conn.execute(text("INSERT INTO dim_room (facility_id, room_code, room_type, capacity) VALUES (:f, :c, 'classroom', 40) RETURNING room_id"), {"f":fa_id, "c":f"R-{f_idx}-101"}).fetchone()[0]
            conn.execute(text("INSERT INTO fact_room_usage (room_id, usage_date, slot, is_occupied) VALUES (:r, :d, '08:00', true)"), {"r":rm_id, "d":date(2024,11,20)})
            conn.execute(text("INSERT INTO fact_it_equipment (facility_id, equipment_type, condition) VALUES (:f, 'computer', 'good')"), {"f":fa_id})
            conn.execute(text("INSERT INTO fact_maintenance_work (facility_id, description, work_type, start_date, status) VALUES (:f, 'Paint', 'repair', :d, 'completed')"), {"f":fa_id, "d":date(2024,10,1)})

            # Partnerships
            p_inst_id = random.choice(partner_inst_ids)
            ag_id = conn.execute(text("INSERT INTO fact_agreement (faculty_id, partner_id, agreement_type, start_date, status) VALUES (:f, :p, 'erasmus', :d, 'active') RETURNING agreement_id"), {"f":f_id, "p":p_inst_id, "d":date(2024,1,1)}).fetchone()[0]
            # Need a valid student_id from THIS faculty
            sample_stu_id = conn.execute(text("SELECT student_id FROM dim_student WHERE faculty_id = :f LIMIT 1"), {"f":f_id}).fetchone()[0]
            conn.execute(text("INSERT INTO fact_student_mobility (student_id, partner_id, agreement_id, direction, academic_year, start_date) VALUES (:s, :p, :a, 'outgoing', '2024-2025', :d)"), {"s":sample_stu_id, "p":p_inst_id, "a":ag_id, "d":date(2024,11,1)})
            conn.execute(text("INSERT INTO fact_intl_project (faculty_id, partner_id, title, project_type, start_date) VALUES (:f, :p, 'Horizon Europe', 'horizon', :d)"), {"f":f_id, "p":p_inst_id, "d":date(2024,1,1)})
            conn.execute(text("INSERT INTO fact_academic_network (faculty_id, network_name) VALUES (:f, 'AUF')"), {"f":f_id})
            conn.execute(text("INSERT INTO dim_employer_partner (faculty_id, partner_name, country) VALUES (:f, 'Google', 'USA')"), {"f":f_id})

    print("Success! All 42 tables seeded correctly.")

if __name__ == "__main__":
    seed()
