from __future__ import annotations

import json
import math
import os
import random
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import psycopg

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://postgres:postgres@localhost:5432/faculty_kpi",
)


def execute_batch(cursor, query: str, rows: list[tuple]) -> None:
    cursor.executemany(query, rows)


def main() -> None:
    faculties = [
        (str(uuid4()), "Faculté des Sciences", "Tunis", "Pr. Leila Ben Ahmed", 1960),
        (str(uuid4()), "Faculté d'Ingénierie", "Sfax", "Pr. Mehdi Karray", 1975),
        (str(uuid4()), "Faculté de Médecine", "Sousse", "Pr. Sarra Trabelsi", 1965),
        (str(uuid4()), "Faculté des Lettres", "Manouba", "Pr. Hedi Slim", 1970),
        (str(uuid4()), "Faculté de Droit", "Tunis", "Pr. Monia Majri", 1962),
        (str(uuid4()), "Institut Supérieur de Gestion", "Tunis", "Pr. Walid Belhedi", 1980),
    ]
    years = [
        "2018-2019",
        "2019-2020",
        "2020-2021",
        "2021-2022",
        "2022-2023",
        "2023-2024",
        "2024-2025",
        "2025-2026",
    ]

    with psycopg.connect(DATABASE_URL) as conn:
        with conn.cursor() as cur:
            print("Cleaning up old data...")
            cur.execute("TRUNCATE dim_faculty CASCADE;")
            
            print(f"Seeding {len(faculties)} faculties...")
            execute_batch(
                cur,
                """
                INSERT INTO dim_faculty (faculty_id, faculty_name, city, dean_name, established_year)
                VALUES (%s, %s, %s, %s, %s)
                """,
                faculties,
            )

            academic_rows = []
            employment_rows = []
            finance_rows = []
            esg_rows = []
            hr_rows = []
            research_rows = []
            infra_rows = []
            partnership_rows = []
            iso_rows = []

            for idx, year in enumerate(years):
                year_start = int(year[:4])
                for faculty_index, faculty in enumerate(faculties):
                    faculty_id = faculty[0]
                    # Variance factors
                    strength = 1 + (faculty_index * 0.08)
                    growth = 1 + (idx * 0.03)
                    
                    base_students = int((1200 + idx * 80) * strength)
                    success_rate = round(min(98, 70 + idx * 2.2 + faculty_index * 1.5 + random.uniform(-2, 2)), 2)
                    dropout_rate = round(max(2, 12.4 - idx * 0.9 - faculty_index * 0.3 + random.uniform(-1, 1)), 2)
                    repetition_rate = round(max(3, 8.5 - idx * 0.5 - faculty_index * 0.2 + random.uniform(-1, 1)), 2)
                    progression_rate = round(min(96, 75 + idx * 1.8 + faculty_index * 0.6 + random.uniform(-2, 2)), 2)
                    
                    employability_rate = round(min(95, 65 + idx * 3.1 + faculty_index * 1.4 + random.uniform(-3, 3)), 2)
                    avg_days_to_hire = max(45, 210 - idx * 18 - faculty_index * 8 + random.randint(-10, 10))
                    
                    allocated = round((2_500_000 + idx * 320_000) * strength * growth, 2)
                    consumed = round(allocated * (0.75 + idx * 0.02 + faculty_index * 0.01 + random.uniform(-0.05, 0.05)), 2)
                    execution_rate = round((consumed / allocated) * 100, 2)
                    
                    energy = round((450_000 - idx * 22_000) * strength + random.uniform(-5000, 5000), 2)
                    co2 = round(energy * (0.24 - idx * 0.01), 2)
                    
                    total_headcount = int((280 + idx * 15) * strength)
                    publications = int((140 + idx * 22) * strength + random.randint(-10, 10))
                    active_projects = int((30 + idx * 5) * strength + random.randint(-3, 3))
                    
                    occupancy_rate = round(min(99, 62 + idx * 3.8 + faculty_index * 1.5 + random.uniform(-5, 5)), 2)
                    active_agreements = int((32 + idx * 4) * strength + random.randint(-2, 2))

                    dept_mix = {
                        "teaching": round(consumed * 0.40, 2),
                        "research": round(consumed * 0.25, 2),
                        "infrastructure": round(consumed * 0.20, 2),
                        "student_life": round(consumed * 0.15, 2),
                    }

                    academic_rows.append(
                        (str(uuid4()), faculty_id, year, "S1", base_students, success_rate,
                         round(min(100, 80 + idx * 1.5 + faculty_index + random.uniform(-3, 3)), 2),
                         dropout_rate, repetition_rate, round(12.5 + idx * 0.4 + random.uniform(-1, 1), 2), progression_rate)
                    )
                    employment_rows.append(
                        (str(uuid4()), faculty_id, year_start - 3, year_start + 1, int(base_students * 0.82),
                         employability_rate, avg_days_to_hire, round(50 + idx * 2.1, 2),
                         round(25 + idx * 1.8, 2), round(72 + idx * 1.2, 2))
                    )
                    finance_rows.append(
                        (str(uuid4()), faculty_id, year_start, allocated, consumed, execution_rate,
                         round((consumed / max(base_students, 1)), 2), json.dumps(dept_mix))
                    )
                    esg_rows.append(
                        (str(uuid4()), faculty_id, year_start, energy, co2,
                         round(40 + idx * 4.2, 2), round(32 + idx * 3.5, 2), round(6.5 + idx * 0.3, 2))
                    )
                    hr_rows.append(
                        (str(uuid4()), faculty_id, year, int(total_headcount * 0.72), int(total_headcount * 0.28),
                         total_headcount, round(max(2, 8.2 - idx * 0.4), 2), round(16 + idx * 3.2, 2),
                         round(14 + idx * 1.1, 2), round(max(1, 5.8 - idx * 0.3), 2))
                    )
                    research_rows.append(
                        (str(uuid4()), faculty_id, year_start, publications, int(publications * (0.35 + idx * 0.02)),
                         active_projects, round((850_000 + idx * 120_000) * strength, 2),
                         int((5 + idx) * strength), int((15 + idx * 1.5) * strength))
                    )
                    infra_rows.append(
                        (str(uuid4()), faculty_id, f"{year_start}-S1", occupancy_rate,
                         round(min(100, 78 + idx * 2.2), 2), round(min(100, 72 + idx * 3.1), 2),
                         max(1, 10 - idx), max(1, 15 - idx * 2))
                    )
                    partnership_rows.append(
                        (str(uuid4()), faculty_id, year, active_agreements, int((45 + idx * 6) * strength),
                         int((35 + idx * 5) * strength), int((12 + idx * 2) * strength), int((10 + idx * 2) * strength))
                    )
                    
                    # ISO Certification progression
                    iso_9001 = min(100, 20 + idx * 12 + faculty_index * 5 + random.uniform(-5, 5))
                    iso_21001 = min(100, 10 + idx * 15 + faculty_index * 3 + random.uniform(-5, 5))
                    iso_14001 = min(100, 5 + idx * 10 + faculty_index * 2 + random.uniform(-5, 5))
                    iso_27001 = min(100, 2 + idx * 8 + faculty_index * 1 + random.uniform(-5, 5))
                    steps = min(40, int((idx + 1) * 5 * strength))
                    
                    iso_rows.append(
                        (str(uuid4()), faculty_id, year, 
                         round(iso_9001, 2), round(iso_21001, 2), round(iso_14001, 2), round(iso_27001, 2),
                         steps, 40, round(50 + iso_9001 * 0.4, 2), max(0, 15 - idx * 2))
                    )

            print("Inserting Academic summaries...")
            execute_batch(cur, "INSERT INTO kpi_academic_summary (summary_id, faculty_id, academic_year, semester, total_students, success_rate, attendance_rate, dropout_rate, repetition_rate, avg_grade, progression_rate) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)", academic_rows)
            
            print("Inserting Employment summaries...")
            execute_batch(cur, "INSERT INTO kpi_employment_summary (summary_id, faculty_id, cohort_year, survey_year, total_graduates, employability_rate, avg_days_to_hire, national_partner_rate, intl_partner_rate, field_match_rate) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)", employment_rows)
            
            print("Inserting Finance summaries...")
            execute_batch(cur, "INSERT INTO kpi_finance_summary (summary_id, faculty_id, fiscal_year, total_allocated, total_consumed, execution_rate, cost_per_student, dept_spend_json) VALUES (%s,%s,%s,%s,%s,%s,%s,%s)", finance_rows)
            
            print("Inserting ESG summaries...")
            execute_batch(cur, "INSERT INTO kpi_esg_summary (summary_id, faculty_id, year, total_energy_kwh, total_co2_kg, recycling_rate, green_commute_pct, accessibility_index) VALUES (%s,%s,%s,%s,%s,%s,%s,%s)", esg_rows)
            
            print("Inserting HR summaries...")
            execute_batch(cur, "INSERT INTO kpi_hr_summary (summary_id, faculty_id, academic_year, teaching_headcount, admin_headcount, total_headcount, absenteeism_rate, avg_training_hrs, avg_teaching_load_hrs, turnover_rate) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)", hr_rows)
            
            print("Inserting Research summaries...")
            execute_batch(cur, "INSERT INTO kpi_research_summary (summary_id, faculty_id, year, publication_count, intl_pub_count, active_projects, total_funding, patents_filed, academic_partners) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)", research_rows)
            
            print("Inserting Infrastructure summaries...")
            execute_batch(cur, "INSERT INTO kpi_infra_summary (summary_id, faculty_id, semester, occupancy_rate, it_availability_rate, equipment_condition_good_pct, active_works, maintenance_backlog) VALUES (%s,%s,%s,%s,%s,%s,%s,%s)", infra_rows)
            
            print("Inserting Partnership summaries...")
            execute_batch(cur, "INSERT INTO kpi_partnership_summary (summary_id, faculty_id, academic_year, active_agreements, students_outgoing, students_incoming, intl_projects, network_size) VALUES (%s,%s,%s,%s,%s,%s,%s,%s)", partnership_rows)
            
            print("Inserting ISO summaries...")
            execute_batch(cur, "INSERT INTO kpi_iso_summary (summary_id, faculty_id, academic_year, iso_9001_progress, iso_21001_progress, iso_14001_progress, iso_27001_progress, steps_completed, total_steps, audit_score, non_conformities) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)", iso_rows)

            print("Resetting Realtime Energy table...")
            cur.execute("TRUNCATE kpi_energy_realtime;")
            realtime_rows = []
            now_utc = datetime.now(timezone.utc)
            for step in range(360): # 6 hours of data
                point_time = now_utc - timedelta(minutes=360 - step)
                hour = point_time.hour + point_time.minute / 60
                day_wave = 0.65 + 0.35 * math.sin(((hour - 7) / 24) * 2 * math.pi)
                for faculty in faculties:
                    base = 10.5 + random.uniform(-2, 2)
                    energy = max(0.5, base * (0.8 + day_wave) / 3.0)
                    co2 = energy * 0.31
                    temperature = 20 + 8 * math.sin(((hour - 5) / 24) * 2 * math.pi)
                    occupancy = max(5.0, min(98.0, 30 + day_wave * 60 + random.uniform(-5, 5)))
                    realtime_rows.append((str(uuid4()), faculty[0], point_time, round(energy, 3), round(co2, 3), round(temperature, 2), round(occupancy, 2)))
            
            execute_batch(cur, "INSERT INTO kpi_energy_realtime (event_id, faculty_id, recorded_at, energy_kwh, co2_kg, temperature_c, occupancy_pct) VALUES (%s, %s, %s, %s, %s, %s, %s)", realtime_rows)

    print("Comprehensive Demo data seeded successfully!")


if __name__ == "__main__":
    main()
