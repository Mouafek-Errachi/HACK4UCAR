from __future__ import annotations
import random
from uuid import uuid4
import psycopg
import os

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/faculty_kpi")

def main():
    with psycopg.connect(DATABASE_URL) as conn:
        with conn.cursor() as cur:
            # Get faculties
            cur.execute("SELECT faculty_id, faculty_name FROM dim_faculty;")
            faculties = cur.fetchall()
            if not faculties:
                print("No faculties found. Run seed_demo_data.py first.")
                return

            print("Seeding dimensions (departments, programs, staff)...")
            
            depts = ["Informatique", "Mathématiques", "Physique", "Biologie", "Gestion", "Droit"]
            programs = ["Licence", "Master", "Doctorat", "Ingénieur"]
            
            staff_ids = []
            student_ids = []
            
            for faculty_id, faculty_name in faculties:
                # Seed Departments
                for d_name in depts:
                    dept_id = str(uuid4())
                    cur.execute("INSERT INTO dim_department (department_id, faculty_id, dept_name) VALUES (%s, %s, %s);", (dept_id, faculty_id, d_name))
                    
                    # Seed Staff
                    for i in range(5):
                        staff_id = str(uuid4())
                        role = "teaching" if i < 3 else "administrative"
                        cur.execute("""
                            INSERT INTO dim_staff (staff_id, faculty_id, department_id, staff_code, full_name, role_type, contract_type, hire_date)
                            VALUES (%s, %s, %s, %s, %s, %s, %s, %s);
                        """, (staff_id, faculty_id, dept_id, f"ST-{faculty_name[:3]}-{d_name[:3]}-{i}", f"Staff {i} {d_name}", role, "permanent", "2010-01-01"))
                        staff_ids.append(staff_id)

                # Seed Programs
                for p_name in programs:
                    prog_id = str(uuid4())
                    cur.execute("INSERT INTO dim_program (program_id, faculty_id, program_name, degree_level) VALUES (%s, %s, %s, %s);", (prog_id, faculty_id, f"{p_name} en {faculty_name}", p_name))
                    
                    # Seed Students
                    for i in range(20):
                        student_id = str(uuid4())
                        cur.execute("""
                            INSERT INTO dim_student (student_id, faculty_id, program_id, student_code, full_name, cohort_year)
                            VALUES (%s, %s, %s, %s, %s, %s);
                        """, (student_id, faculty_id, prog_id, f"STD-{faculty_name[:3]}-{i}-{random.randint(1000,9999)}", f"Student {i} {p_name}", 2023))
                        student_ids.append(student_id)

            print(f"Seeded {len(staff_ids)} staff and {len(student_ids)} students.")
            
            # Seed some fact rows for the chatbot
            print("Seeding some fact rows (grades, attendance)...")
            
            # Get some courses (need to create them first)
            cur.execute("SELECT program_id FROM dim_program LIMIT 10;")
            prog_ids = [r[0] for r in cur.fetchall()]
            
            course_ids = []
            for p_id in prog_ids:
                for i in range(3):
                    c_id = str(uuid4())
                    cur.execute("INSERT INTO dim_course (course_id, program_id, course_code, course_name, credits, semester) VALUES (%s, %s, %s, %s, %s, %s);", 
                                (c_id, p_id, f"CRS-{p_id[:4]}-{i}", f"Course {i}", 3, 1))
                    course_ids.append(c_id)

            # Grades
            sample_students = random.sample(student_ids, min(100, len(student_ids)))
            for s_id in sample_students:
                for c_id in random.sample(course_ids, 2):
                    cur.execute("""
                        INSERT INTO fact_grades (student_id, course_id, semester, academic_year, midterm_score, final_score)
                        VALUES (%s, %s, %s, %s, %s, %s);
                    """, (s_id, c_id, "S1", "2024-2025", random.uniform(8, 18), random.uniform(8, 18)))

            conn.commit()
            print("Fact tables seeded successfully.")

if __name__ == "__main__":
    main()
