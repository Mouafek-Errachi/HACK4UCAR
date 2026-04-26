"""
db_writer.py — Layer 5
SQLAlchemy batch UPSERT + KPI summary computation.
Respects FK insertion order; uses transactions per domain.
"""
from __future__ import annotations
import os, uuid
from datetime import datetime
from typing import Any

from loguru import logger
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine

# ── Connection ─────────────────────────────────────────────────────────────────
def get_engine() -> Engine:
    url = (
        f"postgresql+psycopg2://"
        f"{os.getenv('DB_USER','postgres')}:{os.getenv('DB_PASSWORD','postgres')}"
        f"@{os.getenv('DB_HOST','localhost')}:{os.getenv('DB_PORT','5432')}"
        f"/{os.getenv('DB_NAME','university_kpi')}"
    )
    return create_engine(url, pool_pre_ping=True)


# ── Lookup helpers ─────────────────────────────────────────────────────────────
def _build_lookups(conn) -> dict[str, dict]:
    lk: dict[str, dict] = {}
    lk["faculty"]  = {r.faculty_name: str(r.faculty_id)
                      for r in conn.execute(text("SELECT faculty_id, faculty_name FROM dim_faculty"))}
    lk["dept"]     = {r.dept_name: str(r.department_id)
                      for r in conn.execute(text("SELECT department_id, dept_name FROM dim_department"))}
    lk["program"]  = {r.program_name: str(r.program_id)
                      for r in conn.execute(text("SELECT program_id, program_name FROM dim_program"))}
    lk["course"]   = {r.course_code: str(r.course_id)
                      for r in conn.execute(text("SELECT course_id, course_code FROM dim_course"))}
    lk["student"]  = {r.student_code: str(r.student_id)
                      for r in conn.execute(text("SELECT student_id, student_code FROM dim_student"))}
    lk["staff"]    = {r.staff_code: str(r.staff_id)
                      for r in conn.execute(text("SELECT staff_id, staff_code FROM dim_staff"))}
    lk["researcher"] = {r.staff_id: str(r.researcher_id)
                        for r in conn.execute(text("SELECT researcher_id, staff_id FROM dim_researcher"))}
    lk["category"] = {r.category_name: str(r.category_id)
                      for r in conn.execute(text("SELECT category_id, category_name FROM dim_budget_category"))}
    return lk


# ── Seed dimensions (always present) ──────────────────────────────────────────
FACULTY_NAME = "Faculté des Sciences et Technologies de Tunis"
DEPARTMENTS  = ["Informatique", "Mathématiques", "Physique", "Chimie", "Génie Civil"]
PROGRAMS = [
    ("LF Informatique", "Licence", 3),("Master IA", "Master", 2),
    ("LF Mathématiques", "Licence", 3),("LF Physique", "Licence", 3),
    ("Génie Logiciel", "Ingénieur", 5),("Réseaux & Télécoms", "Ingénieur", 5),
    ("Master Analyse", "Master", 2),("LF Chimie", "Licence", 3),
]
COURSES = [
    ("INFO101","Algorithmique","LF Informatique",1),
    ("INFO102","Bases de données","LF Informatique",1),
    ("INFO201","Systèmes d'exploitation","LF Informatique",2),
    ("INFO202","Réseaux informatiques","LF Informatique",2),
    ("MATH101","Analyse 1","LF Mathématiques",1),
    ("MATH102","Algèbre linéaire","LF Mathématiques",1),
    ("PHYS101","Mécanique","LF Physique",1),
    ("CHIM101","Chimie générale","LF Chimie",1),
]
BUDGET_CATS = [
    ("Salaires","personnel"),("Équipements","capital"),
    ("Fonctionnement","operational"),("Recherche","research"),("Infrastructures","infrastructure"),
]


def seed_dimensions(conn) -> dict[str, dict]:
    """Insert core dimension rows that must exist before any facts are written."""
    # dim_faculty
    conn.execute(text("""
        INSERT INTO dim_faculty (faculty_id, faculty_name, dean_name, established_year, city, country)
        VALUES (gen_random_uuid(),:name,'Pr. Dean Al-Tunis',1970,'Tunis','Tunisia')
        ON CONFLICT DO NOTHING
    """), {"name": FACULTY_NAME})
    fac_id = conn.execute(text(
        "SELECT faculty_id FROM dim_faculty WHERE faculty_name=:n"), {"n": FACULTY_NAME}
    ).scalar()

    # dim_department
    for dept in DEPARTMENTS:
        conn.execute(text("""
            INSERT INTO dim_department (department_id, faculty_id, dept_name)
            VALUES (gen_random_uuid(),:fid,:dn) ON CONFLICT DO NOTHING
        """), {"fid": fac_id, "dn": dept})

    # dim_program
    for pname, dlevel, dur in PROGRAMS:
        conn.execute(text("""
            INSERT INTO dim_program (program_id, faculty_id, program_name, degree_level, duration_years)
            VALUES (gen_random_uuid(),:fid,:pn,:dl,:dy) ON CONFLICT DO NOTHING
        """), {"fid": fac_id, "pn": pname, "dl": dlevel, "dy": dur})

    # dim_course
    prog_map = {r.program_name: str(r.program_id) for r in conn.execute(
        text("SELECT program_id, program_name FROM dim_program"))}
    for code, cname, prog, sem in COURSES:
        pid = prog_map.get(prog)
        if pid:
            conn.execute(text("""
                INSERT INTO dim_course (course_id, program_id, course_code, course_name, semester)
                VALUES (gen_random_uuid(),:pid,:cc,:cn,:sem) ON CONFLICT (course_code) DO NOTHING
            """), {"pid": pid, "cc": code, "cn": cname, "sem": sem})

    # dim_budget_category
    for cname, ctype in BUDGET_CATS:
        conn.execute(text("""
            INSERT INTO dim_budget_category (category_id, category_name, type)
            VALUES (gen_random_uuid(),:cn,:ct) ON CONFLICT DO NOTHING
        """), {"cn": cname, "ct": ctype})

    # dim_academic_year
    for label, start, end, current in [
        ("2022-2023","2022-09-01","2023-07-31", False),
        ("2023-2024","2023-09-01","2024-07-31", False),
        ("2024-2025","2024-09-01","2025-07-31", True),
    ]:
        conn.execute(text("""
            INSERT INTO dim_academic_year (year_id, label, start_date, end_date, is_current)
            VALUES (gen_random_uuid(),:lb,:sd,:ed,:ic) ON CONFLICT (label) DO NOTHING
        """), {"lb": label, "sd": start, "ed": end, "ic": current})

    logger.success("[DB Writer] Core dimensions seeded")
    return _build_lookups(conn)


# ── Row writers ────────────────────────────────────────────────────────────────
def _ensure_student(conn, lk, student_code, full_name, program_name):
    if student_code in lk["student"]:
        return lk["student"][student_code]
    fac_id = next(iter(lk["faculty"].values()))
    prog_id = lk["program"].get(program_name) or next(iter(lk["program"].values()))
    conn.execute(text("""
        INSERT INTO dim_student
            (student_id, faculty_id, program_id, student_code, full_name, cohort_year, enrollment_status)
        VALUES (gen_random_uuid(),:fid,:pid,:sc,:fn,2022,'active')
        ON CONFLICT (student_code) DO NOTHING
    """), {"fid": fac_id, "pid": prog_id, "sc": student_code, "fn": full_name or student_code})
    sid = conn.execute(text(
        "SELECT student_id FROM dim_student WHERE student_code=:sc"), {"sc": student_code}
    ).scalar()
    lk["student"][student_code] = str(sid)
    return str(sid)


def _ensure_staff(conn, lk, staff_code, full_name, dept_name, role, contract, hire_date):
    if staff_code in lk["staff"]:
        return lk["staff"][staff_code]
    fac_id = next(iter(lk["faculty"].values()))
    dept_id = lk["dept"].get(dept_name)
    conn.execute(text("""
        INSERT INTO dim_staff
            (staff_id, faculty_id, department_id, staff_code, full_name,
             role_type, contract_type, hire_date)
        VALUES (gen_random_uuid(),:fid,:did,:sc,:fn,:rt,:ct,:hd)
        ON CONFLICT (staff_code) DO NOTHING
    """), {"fid": fac_id, "did": dept_id, "sc": staff_code, "fn": full_name,
           "rt": role, "ct": contract, "hd": hire_date})
    sid = conn.execute(text(
        "SELECT staff_id FROM dim_staff WHERE staff_code=:sc"), {"sc": staff_code}).scalar()
    lk["staff"][staff_code] = str(sid)
    return str(sid)


def _ensure_researcher(conn, lk, staff_id_str):
    if staff_id_str in lk["researcher"]:
        return lk["researcher"][staff_id_str]
    conn.execute(text("""
        INSERT INTO dim_researcher (researcher_id, staff_id)
        VALUES (gen_random_uuid(),:sid) ON CONFLICT (staff_id) DO NOTHING
    """), {"sid": staff_id_str})
    rid = conn.execute(text(
        "SELECT researcher_id FROM dim_researcher WHERE staff_id=CAST(:sid AS uuid)"),
        {"sid": staff_id_str}).scalar()
    if rid:
        lk["researcher"][staff_id_str] = str(rid)
    return lk["researcher"].get(staff_id_str)


def _ensure_facility(conn, lk, facility_name, facility_type="building", faculty_name=None, **attrs):
    faculty_key = faculty_name or FACULTY_NAME
    fac_id = lk["faculty"].get(faculty_key) or next(iter(lk["faculty"].values()))
    facility_name = facility_name or "Main Campus"
    cached = lk.setdefault("facility", {})
    if facility_name in cached:
        return cached[facility_name]
    row = conn.execute(text("""
        SELECT facility_id FROM dim_facility
        WHERE faculty_id = CAST(:fid AS uuid) AND name = :name
        LIMIT 1
    """), {"fid": fac_id, "name": facility_name}).scalar()
    if row:
        cached[facility_name] = str(row)
        return str(row)
    conn.execute(text("""
        INSERT INTO dim_facility
            (facility_id, faculty_id, name, type, area_sqm, construction_year,
             accessibility_score, has_elevator, wheelchair_access, parking_spaces)
        VALUES (gen_random_uuid(), CAST(:fid AS uuid), :name, :type, :area, :year,
                :accessibility, :elevator, :wheelchair, :parking)
    """), {
        "fid": fac_id,
        "name": facility_name,
        "type": facility_type,
        "area": attrs.get("area_sqm"),
        "year": attrs.get("construction_year"),
        "accessibility": attrs.get("accessibility_score"),
        "elevator": attrs.get("has_elevator", False),
        "wheelchair": attrs.get("wheelchair_access", False),
        "parking": attrs.get("parking_spaces"),
    })
    row = conn.execute(text("""
        SELECT facility_id FROM dim_facility
        WHERE faculty_id = CAST(:fid AS uuid) AND name = :name
        LIMIT 1
    """), {"fid": fac_id, "name": facility_name}).scalar()
    cached[facility_name] = str(row)
    return str(row)


def _ensure_room(conn, lk, room_code, facility_name, room_type="classroom", **attrs):
    cached = lk.setdefault("room", {})
    if room_code in cached:
        return cached[room_code]
    facility_id = _ensure_facility(conn, lk, facility_name, attrs.get("_facility_type", "building"), attrs.get("_faculty_name"))
    row = conn.execute(text("""
        SELECT room_id FROM dim_room WHERE room_code = :code LIMIT 1
    """), {"code": room_code}).scalar()
    if row:
        cached[room_code] = str(row)
        return str(row)
    conn.execute(text("""
        INSERT INTO dim_room
            (room_id, facility_id, room_code, room_type, capacity, floor,
             has_projector, has_smartboard, has_ac, is_accessible, is_active)
        VALUES (gen_random_uuid(), CAST(:fid AS uuid), :code, :type, :capacity, :floor,
                :projector, :smartboard, :ac, :accessible, :active)
    """), {
        "fid": facility_id,
        "code": room_code,
        "type": room_type,
        "capacity": attrs.get("capacity", 0),
        "floor": attrs.get("floor"),
        "projector": attrs.get("has_projector", False),
        "smartboard": attrs.get("has_smartboard", False),
        "ac": attrs.get("has_ac", False),
        "accessible": attrs.get("is_accessible", False),
        "active": attrs.get("is_active", True),
    })
    row = conn.execute(text("SELECT room_id FROM dim_room WHERE room_code = :code"), {"code": room_code}).scalar()
    cached[room_code] = str(row)
    return str(row)


def _ensure_graduate(conn, lk, student_code, graduation_year, program_name=None, final_gpa=None, graduation_date=None):
    cached = lk.setdefault("graduate", {})
    if student_code in cached:
        return cached[student_code]
    student_id = lk["student"].get(student_code)
    if not student_id:
        return None
    row = conn.execute(text("""
        SELECT graduate_id FROM dim_graduate
        WHERE student_id = CAST(:sid AS uuid) AND graduation_year = :gy
        LIMIT 1
    """), {"sid": student_id, "gy": graduation_year}).scalar()
    if row:
        cached[student_code] = str(row)
        return str(row)
    program_id = lk["program"].get(program_name) or next(iter(lk["program"].values()))
    conn.execute(text("""
        INSERT INTO dim_graduate
            (graduate_id, student_id, graduation_year, program_id, final_gpa, graduation_date)
        VALUES (gen_random_uuid(), CAST(:sid AS uuid), :gy, CAST(:pid AS uuid), :gpa, :gd)
    """), {
        "sid": student_id,
        "gy": graduation_year,
        "pid": program_id,
        "gpa": final_gpa,
        "gd": graduation_date,
    })
    row = conn.execute(text("""
        SELECT graduate_id FROM dim_graduate
        WHERE student_id = CAST(:sid AS uuid) AND graduation_year = :gy
        LIMIT 1
    """), {"sid": student_id, "gy": graduation_year}).scalar()
    cached[student_code] = str(row)
    return str(row)


def _ensure_employer_partner(conn, lk, partner_name, country, is_international=False, sector=None, agreement_start=None, agreement_end=None, agreement_type=None):
    cached = lk.setdefault("employer_partner", {})
    if partner_name in cached:
        return cached[partner_name]
    fac_id = next(iter(lk["faculty"].values()))
    row = conn.execute(text("""
        SELECT partner_id FROM dim_employer_partner
        WHERE faculty_id = CAST(:fid AS uuid) AND partner_name = :name AND country = :country
        LIMIT 1
    """), {"fid": fac_id, "name": partner_name, "country": country}).scalar()
    if row:
        cached[partner_name] = str(row)
        return str(row)
    conn.execute(text("""
        INSERT INTO dim_employer_partner
            (partner_id, faculty_id, partner_name, country, is_international, sector, agreement_start, agreement_end, agreement_type, is_active)
        VALUES (gen_random_uuid(), CAST(:fid AS uuid), :name, :country, :intl, :sector, :start, :end, :atype, TRUE)
    """), {
        "fid": fac_id,
        "name": partner_name,
        "country": country,
        "intl": is_international,
        "sector": sector,
        "start": agreement_start,
        "end": agreement_end,
        "atype": agreement_type,
    })
    row = conn.execute(text("""
        SELECT partner_id FROM dim_employer_partner
        WHERE faculty_id = CAST(:fid AS uuid) AND partner_name = :name AND country = :country
        LIMIT 1
    """), {"fid": fac_id, "name": partner_name, "country": country}).scalar()
    cached[partner_name] = str(row)
    return str(row)


def _ensure_partner_institution(conn, lk, partner_name, country, city=None, institution_type="other", world_ranking=None, website=None):
    cached = lk.setdefault("partner_institution", {})
    if partner_name in cached:
        return cached[partner_name]
    row = conn.execute(text("""
        SELECT partner_id FROM dim_partner_institution
        WHERE institution_name = :name AND country = :country
        LIMIT 1
    """), {"name": partner_name, "country": country}).scalar()
    if row:
        cached[partner_name] = str(row)
        return str(row)
    conn.execute(text("""
        INSERT INTO dim_partner_institution
            (partner_id, institution_name, country, city, institution_type, world_ranking, is_active, website)
        VALUES (gen_random_uuid(), :name, :country, :city, :itype, :rank, TRUE, :website)
    """), {
        "name": partner_name,
        "country": country,
        "city": city,
        "itype": institution_type,
        "rank": world_ranking,
        "website": website,
    })
    row = conn.execute(text("""
        SELECT partner_id FROM dim_partner_institution
        WHERE institution_name = :name AND country = :country
        LIMIT 1
    """), {"name": partner_name, "country": country}).scalar()
    cached[partner_name] = str(row)
    return str(row)


def _ensure_agreement(conn, lk, faculty_name, partner_name, country, agreement_type, start_date, end_date=None, status="active", domains_covered=None, signed_by=None):
    fac_id = lk["faculty"].get(faculty_name) or next(iter(lk["faculty"].values()))
    partner_id = _ensure_partner_institution(conn, lk, partner_name, country, None, "other")
    conn.execute(text("""
        INSERT INTO fact_agreement
            (agreement_id, faculty_id, partner_id, agreement_type, start_date, end_date, status, domains_covered, signed_by)
        VALUES (gen_random_uuid(), CAST(:fid AS uuid), CAST(:pid AS uuid), :atype, :sd, :ed, :status, :domains, :signed_by)
    """), {
        "fid": fac_id,
        "pid": partner_id,
        "atype": agreement_type,
        "sd": start_date,
        "ed": end_date,
        "status": status,
        "domains": domains_covered,
        "signed_by": signed_by,
    })
    row = conn.execute(text("""
        SELECT agreement_id FROM fact_agreement
        WHERE faculty_id = CAST(:fid AS uuid) AND partner_id = CAST(:pid AS uuid)
          AND agreement_type = :atype AND start_date = :sd
        ORDER BY created_at DESC
        LIMIT 1
    """), {"fid": fac_id, "pid": partner_id, "atype": agreement_type, "sd": start_date}).scalar()
    return str(row) if row else None


def write_rows(valid_rows: list[dict], engine: Engine) -> dict[str, int]:
    counts: dict[str, int] = {}
    with engine.begin() as conn:
        lk = seed_dimensions(conn)
        for row in valid_rows:
            target = row.get("_target", "unknown")
            try:
                with conn.begin_nested():
                    if target == "dim_staff":
                        _ensure_staff(
                            conn,
                            lk,
                            row["staff_code"],
                            row["full_name"],
                            row.get("_dept_name", ""),
                            row.get("role_type", "teaching"),
                            row.get("contract_type", "permanent"),
                            row.get("hire_date", "2010-01-01"),
                        )
                        counts[target] = counts.get(target, 0) + 1

                    elif target == "fact_attendance_hr":
                        sc = row["_staff_code"]
                        sid = lk["staff"].get(sc)
                        if not sid:
                            continue
                        conn.execute(
                            text(
                                """
                                INSERT INTO fact_attendance_hr
                                    (record_id, staff_id, month, working_days, days_present, days_absent, absence_reason)
                                VALUES (gen_random_uuid(), CAST(:sid AS uuid), :mo, :wd, :dp, :da, :ar)
                                ON CONFLICT (staff_id, month) DO UPDATE SET
                                    days_present = EXCLUDED.days_present,
                                    days_absent = EXCLUDED.days_absent
                                """
                            ),
                            {
                                "sid": sid,
                                "mo": row["month"],
                                "wd": row["working_days"],
                                "dp": row["days_present"],
                                "da": row["days_absent"],
                                "ar": row.get("absence_reason"),
                            },
                        )
                        counts[target] = counts.get(target, 0) + 1

                    elif target == "fact_training":
                        sc = row["_staff_code"]
                        sid = lk["staff"].get(sc)
                        if not sid:
                            continue
                        conn.execute(
                            text(
                                """
                                INSERT INTO fact_training
                                    (training_id, staff_id, training_name, type, provider,
                                     hours, completion_date, is_certified, academic_year)
                                VALUES (gen_random_uuid(), CAST(:sid AS uuid), :tn, :tp, :pr, :hr, :cd, :ic, :ay)
                                """
                            ),
                            {
                                "sid": sid,
                                "tn": row["training_name"],
                                "tp": row["type"],
                                "pr": row.get("provider"),
                                "hr": row["hours"],
                                "cd": row["completion_date"],
                                "ic": row.get("is_certified", False),
                                "ay": row["academic_year"],
                            },
                        )
                        counts[target] = counts.get(target, 0) + 1

                    elif target == "fact_enrollment":
                        sc = row["_student_code"]
                        sid = _ensure_student(
                            conn,
                            lk,
                            sc,
                            row.get("_student_name", ""),
                            row.get("_program_name", ""),
                        )
                        prog_id = lk["program"].get(row.get("_program_name", "")) or next(iter(lk["program"].values()))
                        conn.execute(
                            text(
                                """
                                INSERT INTO fact_enrollment
                                    (enrollment_id, student_id, program_id, academic_year,
                                     status, progression_level, gpa)
                                VALUES (gen_random_uuid(), CAST(:sid AS uuid), CAST(:pid AS uuid), :ay, :st, :pl, :gpa)
                                """
                            ),
                            {
                                "sid": sid,
                                "pid": prog_id,
                                "ay": row["academic_year"],
                                "st": row["status"],
                                "pl": row.get("progression_level", 1),
                                "gpa": row.get("gpa"),
                            },
                        )
                        counts[target] = counts.get(target, 0) + 1

                    elif target == "fact_grades":
                        sc = row["_student_code"]
                        cc = row["_course_code"]
                        sid = lk["student"].get(sc)
                        cid = lk["course"].get(cc)
                        if not sid or not cid:
                            continue
                        conn.execute(
                            text(
                                """
                                INSERT INTO fact_grades
                                    (grade_id, student_id, course_id, semester, academic_year,
                                     midterm_score, final_score, continuous_score,
                                     grade_letter, is_pass, is_repeat, attempt_number)
                                VALUES (gen_random_uuid(), CAST(:sid AS uuid), CAST(:cid AS uuid), :sm, :ay,
                                        :ms, :fs, :cs, :gl, :ip, :ir, :an)
                                ON CONFLICT DO NOTHING
                                """
                            ),
                            {
                                "sid": sid,
                                "cid": cid,
                                "sm": row.get("semester", "S1"),
                                "ay": row.get("academic_year", "2024-2025"),
                                "ms": row.get("midterm_score"),
                                "fs": row.get("final_score"),
                                "cs": row.get("continuous_score"),
                                "gl": row.get("grade_letter"),
                                "ip": row.get("is_pass"),
                                "ir": row.get("is_repeat", False),
                                "an": row.get("attempt_number", 1),
                            },
                        )
                        counts[target] = counts.get(target, 0) + 1

                    elif target == "fact_attendance":
                        sc = row["_student_code"]
                        cc = row["_course_code"]
                        sid = lk["student"].get(sc)
                        cid = lk["course"].get(cc) or next(iter(lk["course"].values()))
                        if not sid:
                            continue
                        conn.execute(
                            text(
                                """
                                INSERT INTO fact_attendance
                                    (record_id, student_id, course_id, session_date, slot, status, academic_year)
                                VALUES (gen_random_uuid(), CAST(:sid AS uuid), CAST(:cid AS uuid), :sd, :sl, :st, :ay)
                                """
                            ),
                            {
                                "sid": sid,
                                "cid": cid,
                                "sd": row["session_date"],
                                "sl": row.get("slot", "AM1"),
                                "st": row["status"],
                                "ay": row.get("academic_year", "2024-2025"),
                            },
                        )
                        counts[target] = counts.get(target, 0) + 1

                    elif target == "fact_budget":
                        fac_id = next(iter(lk["faculty"].values()))
                        dept_id = lk["dept"].get(row["_dept_name"])
                        cat_id = lk["category"].get(row["_category_name"])
                        if not dept_id:
                            dept_id = next(iter(lk["dept"].values()))
                        if not cat_id:
                            cat_id = next(iter(lk["category"].values()))
                        conn.execute(
                            text(
                                """
                                INSERT INTO fact_budget
                                    (budget_id, faculty_id, department_id, category_id,
                                     fiscal_year, allocated_amount, consumed_amount)
                                VALUES (gen_random_uuid(), CAST(:fid AS uuid), CAST(:did AS uuid), CAST(:cid AS uuid),
                                        :fy, :al, :co)
                                ON CONFLICT DO NOTHING
                                """
                            ),
                            {
                                "fid": fac_id,
                                "did": dept_id,
                                "cid": cat_id,
                                "fy": row["fiscal_year"],
                                "al": row["allocated_amount"],
                                "co": row["consumed_amount"],
                            },
                        )
                        counts[target] = counts.get(target, 0) + 1

                    elif target == "fact_publication":
                        sc = row["_staff_code"]
                        sid = lk["staff"].get(sc)
                        if not sid:
                            continue
                        rid = _ensure_researcher(conn, lk, sid)
                        if not rid:
                            continue
                        fac_id = next(iter(lk["faculty"].values()))
                        conn.execute(
                            text(
                                """
                                INSERT INTO fact_publication
                                    (pub_id, researcher_id, faculty_id, title, pub_type,
                                     publication_year, journal_or_venue, doi, indexed_in,
                                     is_international, citation_count)
                                VALUES (gen_random_uuid(), CAST(:rid AS uuid), CAST(:fid AS uuid), :ti, :pt,
                                        :py, :jv, :doi, :idx, :intl, :cit)
                                """
                            ),
                            {
                                "rid": rid,
                                "fid": fac_id,
                                "ti": row["title"],
                                "pt": row["pub_type"],
                                "py": row["publication_year"],
                                "jv": row.get("journal_or_venue"),
                                "doi": row.get("doi"),
                                "idx": row.get("indexed_in"),
                                "intl": row.get("is_international", False),
                                "cit": row.get("citation_count", 0),
                            },
                        )
                        counts[target] = counts.get(target, 0) + 1

                    elif target == "fact_research_project":
                        fac_id = next(iter(lk["faculty"].values()))
                        lead_sc = row.get("_lead_staff_code", "")
                        lead_rid = None
                        if lead_sc and lead_sc in lk["staff"]:
                            lead_rid = _ensure_researcher(conn, lk, lk["staff"][lead_sc])
                        conn.execute(
                            text(
                                """
                                INSERT INTO fact_research_project
                                    (project_id, faculty_id, title, status, start_date, end_date,
                                     funding_amount, funding_source, funding_type, is_international,
                                     lead_researcher_id)
                                VALUES (gen_random_uuid(), CAST(:fid AS uuid), :ti, :st, :sd, :ed,
                                        :fa, :fs, :ft, :intl, CAST(:lrid AS uuid))
                                """
                            ),
                            {
                                "fid": fac_id,
                                "ti": row["title"],
                                "st": row["status"],
                                "sd": row["start_date"],
                                "ed": row.get("end_date"),
                                "fa": row.get("funding_amount", 0),
                                "fs": row.get("funding_source"),
                                "ft": row.get("funding_type", "other"),
                                "intl": row.get("is_international", False),
                                "lrid": lead_rid,
                            },
                        )
                        counts[target] = counts.get(target, 0) + 1

                    elif target == "dim_facility":
                        _ensure_facility(
                            conn,
                            lk,
                            row.get("name"),
                            row.get("type", "building"),
                            row.get("_faculty_name"),
                            area_sqm=row.get("area_sqm"),
                            construction_year=row.get("construction_year"),
                            accessibility_score=row.get("accessibility_score"),
                            has_elevator=row.get("has_elevator", False),
                            wheelchair_access=row.get("wheelchair_access", False),
                            parking_spaces=row.get("parking_spaces"),
                        )
                        counts[target] = counts.get(target, 0) + 1

                    elif target == "fact_energy":
                        facility_id = _ensure_facility(
                            conn, lk, row.get("_facility_name"), "building", row.get("_faculty_name")
                        )
                        conn.execute(text("""
                            INSERT INTO fact_energy
                                (record_id, facility_id, month, electricity_kwh, gas_kwh, solar_kwh, co2_kg, cost_tnd)
                            VALUES (gen_random_uuid(), CAST(:fid AS uuid), :month, :electricity, :gas, :solar, :co2, :cost)
                            ON CONFLICT (facility_id, month) DO UPDATE SET
                                electricity_kwh = EXCLUDED.electricity_kwh,
                                gas_kwh = EXCLUDED.gas_kwh,
                                solar_kwh = EXCLUDED.solar_kwh,
                                co2_kg = EXCLUDED.co2_kg,
                                cost_tnd = EXCLUDED.cost_tnd
                        """), {
                            "fid": facility_id,
                            "month": row["month"],
                            "electricity": row.get("electricity_kwh", 0),
                            "gas": row.get("gas_kwh", 0),
                            "solar": row.get("solar_kwh", 0),
                            "co2": row.get("co2_kg"),
                            "cost": row.get("cost_tnd"),
                        })
                        counts[target] = counts.get(target, 0) + 1

                    elif target == "fact_waste":
                        facility_id = _ensure_facility(
                            conn, lk, row.get("_facility_name"), "building", row.get("_faculty_name")
                        )
                        conn.execute(text("""
                            INSERT INTO fact_waste
                                (record_id, facility_id, month, total_waste_kg, recycled_kg, composted_kg, hazardous_kg)
                            VALUES (gen_random_uuid(), CAST(:fid AS uuid), :month, :total, :recycled, :composted, :hazardous)
                            ON CONFLICT (facility_id, month) DO UPDATE SET
                                total_waste_kg = EXCLUDED.total_waste_kg,
                                recycled_kg = EXCLUDED.recycled_kg,
                                composted_kg = EXCLUDED.composted_kg,
                                hazardous_kg = EXCLUDED.hazardous_kg
                        """), {
                            "fid": facility_id,
                            "month": row["month"],
                            "total": row.get("total_waste_kg", 0),
                            "recycled": row.get("recycled_kg", 0),
                            "composted": row.get("composted_kg", 0),
                            "hazardous": row.get("hazardous_kg", 0),
                        })
                        counts[target] = counts.get(target, 0) + 1

                    elif target == "fact_mobility":
                        fac_id = next(iter(lk["faculty"].values()))
                        conn.execute(text("""
                            INSERT INTO fact_mobility
                                (record_id, faculty_id, survey_year, respondent_type, transport_mode, respondent_count)
                            VALUES (gen_random_uuid(), CAST(:fid AS uuid), :year, :rtype, :mode, :count)
                        """), {
                            "fid": fac_id,
                            "year": row["survey_year"],
                            "rtype": row["respondent_type"],
                            "mode": row["transport_mode"],
                            "count": row.get("respondent_count", 1),
                        })
                        counts[target] = counts.get(target, 0) + 1

                    elif target == "dim_room":
                        _ensure_room(
                            conn,
                            lk,
                            row["room_code"],
                            row.get("_facility_name", "Main Campus"),
                            row.get("room_type", "classroom"),
                            capacity=row.get("capacity", 0),
                            floor=row.get("floor"),
                            has_projector=row.get("has_projector", False),
                            has_smartboard=row.get("has_smartboard", False),
                            has_ac=row.get("has_ac", False),
                            is_accessible=row.get("is_accessible", False),
                            is_active=row.get("is_active", True),
                            _faculty_name=row.get("_faculty_name"),
                        )
                        counts[target] = counts.get(target, 0) + 1

                    elif target == "fact_room_usage":
                        room_id = _ensure_room(
                            conn,
                            lk,
                            row.get("_room_code"),
                            row.get("_facility_name", "Main Campus"),
                            "classroom",
                            _faculty_name=row.get("_faculty_name"),
                        )
                        booked_by = None
                        if row.get("_booked_by_code"):
                            booked_by = lk["staff"].get(row["_booked_by_code"])
                        conn.execute(text("""
                            INSERT INTO fact_room_usage
                                (usage_id, room_id, usage_date, slot, is_occupied, actual_attendees, purpose, booked_by)
                            VALUES (gen_random_uuid(), CAST(:rid AS uuid), :date, :slot, :occ, :att, :purpose, CAST(:booked_by AS uuid))
                        """), {
                            "rid": room_id,
                            "date": row["usage_date"],
                            "slot": row.get("slot", "AM1"),
                            "occ": row.get("is_occupied", False),
                            "att": row.get("actual_attendees"),
                            "purpose": row.get("purpose"),
                            "booked_by": booked_by,
                        })
                        counts[target] = counts.get(target, 0) + 1

                    elif target == "fact_it_equipment":
                        facility_id = _ensure_facility(
                            conn, lk, row.get("_facility_name"), "building", row.get("_faculty_name")
                        )
                        conn.execute(text("""
                            INSERT INTO fact_it_equipment
                                (equipment_id, facility_id, equipment_type, brand, model, serial_number,
                                 purchase_date, warranty_end, condition, is_available, last_maintenance, next_maintenance)
                            VALUES (gen_random_uuid(), CAST(:fid AS uuid), :etype, :brand, :model, :serial,
                                    :purchase, :warranty, :condition, :available, :last_maintenance, :next_maintenance)
                        """), {
                            "fid": facility_id,
                            "etype": row["equipment_type"],
                            "brand": row.get("brand"),
                            "model": row.get("model"),
                            "serial": row.get("serial_number"),
                            "purchase": row.get("purchase_date"),
                            "warranty": row.get("warranty_end"),
                            "condition": row.get("condition", "good"),
                            "available": row.get("is_available", True),
                            "last_maintenance": row.get("last_maintenance"),
                            "next_maintenance": row.get("next_maintenance"),
                        })
                        counts[target] = counts.get(target, 0) + 1

                    elif target == "fact_maintenance_work":
                        facility_id = _ensure_facility(
                            conn, lk, row.get("_facility_name"), "building", row.get("_faculty_name")
                        )
                        conn.execute(text("""
                            INSERT INTO fact_maintenance_work
                                (work_id, facility_id, description, work_type, start_date, expected_end_date,
                                 actual_end_date, status, budget_allocated, budget_spent, contractor)
                            VALUES (gen_random_uuid(), CAST(:fid AS uuid), :description, :work_type, :start_date, :expected_end_date,
                                    :actual_end_date, :status, :budget_allocated, :budget_spent, :contractor)
                        """), {
                            "fid": facility_id,
                            "description": row["description"],
                            "work_type": row["work_type"],
                            "start_date": row["start_date"],
                            "expected_end_date": row.get("expected_end_date"),
                            "actual_end_date": row.get("actual_end_date"),
                            "status": row.get("status", "planned"),
                            "budget_allocated": row.get("budget_allocated"),
                            "budget_spent": row.get("budget_spent"),
                            "contractor": row.get("contractor"),
                        })
                        counts[target] = counts.get(target, 0) + 1

                    elif target == "dim_graduate":
                        _ensure_graduate(
                            conn,
                            lk,
                            row["_student_code"],
                            row.get("graduation_year", 2024),
                            row.get("_program_name"),
                            row.get("final_gpa"),
                            row.get("graduation_date"),
                        )
                        counts[target] = counts.get(target, 0) + 1

                    elif target == "fact_employment_outcome":
                        graduate_id = _ensure_graduate(
                            conn,
                            lk,
                            row["_graduate_code"],
                            row.get("survey_year", 2024),
                            row.get("_program_name"),
                        )
                        if not graduate_id:
                            continue
                        conn.execute(text("""
                            INSERT INTO fact_employment_outcome
                                (outcome_id, graduate_id, survey_year, employed_within_6m, employed_within_12m,
                                 days_to_employment, employer_name, employer_sector, employer_country,
                                 employment_type, salary_range, is_field_related)
                            VALUES (gen_random_uuid(), CAST(:gid AS uuid), :survey_year, :employed_6m, :employed_12m,
                                    :days, :employer_name, :employer_sector, :employer_country,
                                    :employment_type, :salary_range, :is_field_related)
                        """), {
                            "gid": graduate_id,
                            "survey_year": row["survey_year"],
                            "employed_6m": row.get("employed_within_6m"),
                            "employed_12m": row.get("employed_within_12m"),
                            "days": row.get("days_to_employment"),
                            "employer_name": row.get("employer_name"),
                            "employer_sector": row.get("employer_sector"),
                            "employer_country": row.get("employer_country"),
                            "employment_type": row.get("employment_type"),
                            "salary_range": row.get("salary_range"),
                            "is_field_related": row.get("is_field_related"),
                        })
                        counts[target] = counts.get(target, 0) + 1

                    elif target == "dim_employer_partner":
                        _ensure_employer_partner(
                            conn,
                            lk,
                            row["partner_name"],
                            row.get("country", "Tunisia"),
                            row.get("is_international", False),
                            row.get("sector"),
                            row.get("agreement_start"),
                            row.get("agreement_end"),
                            row.get("agreement_type"),
                        )
                        counts[target] = counts.get(target, 0) + 1

                    elif target == "fact_agreement":
                        _ensure_agreement(
                            conn,
                            lk,
                            FACULTY_NAME,
                            row["_partner_name"],
                            row.get("country", "Tunisia"),
                            row.get("agreement_type", "other"),
                            row["start_date"],
                            row.get("end_date"),
                            row.get("status", "active"),
                            row.get("domains_covered"),
                            row.get("signed_by"),
                        )
                        counts[target] = counts.get(target, 0) + 1

                    elif target == "fact_student_mobility":
                        student_id = lk["student"].get(row["_student_code"])
                        partner_id = _ensure_partner_institution(
                            conn,
                            lk,
                            row["_partner_name"],
                            row.get("country", "Tunisia"),
                        )
                        if not student_id or not partner_id:
                            continue
                        agreement_id = None
                        if row.get("_agreement_id"):
                            agreement_id = row["_agreement_id"]
                        conn.execute(text("""
                            INSERT INTO fact_student_mobility
                                (mobility_id, student_id, partner_id, agreement_id, direction, program_name,
                                 academic_year, start_date, end_date, duration_weeks, funding_source, status)
                            VALUES (gen_random_uuid(), CAST(:sid AS uuid), CAST(:pid AS uuid), CAST(:aid AS uuid),
                                    :direction, :program_name, :academic_year, :start_date, :end_date,
                                    :duration_weeks, :funding_source, :status)
                        """), {
                            "sid": student_id,
                            "pid": partner_id,
                            "aid": agreement_id,
                            "direction": row["direction"],
                            "program_name": row.get("program_name"),
                            "academic_year": row["academic_year"],
                            "start_date": row["start_date"],
                            "end_date": row.get("end_date"),
                            "duration_weeks": row.get("duration_weeks"),
                            "funding_source": row.get("funding_source"),
                            "status": row.get("status", "completed"),
                        })
                        counts[target] = counts.get(target, 0) + 1

                    elif target == "fact_intl_project":
                        fac_id = next(iter(lk["faculty"].values()))
                        partner_id = None
                        if row.get("_partner_name"):
                            partner_id = _ensure_partner_institution(conn, lk, row["_partner_name"], row.get("country", "Tunisia"))
                        if not partner_id:
                            partner_id = _ensure_partner_institution(conn, lk, "Unknown Partner", row.get("country", "Tunisia"))
                        conn.execute(text("""
                            INSERT INTO fact_intl_project
                                (project_id, faculty_id, partner_id, title, project_type, funding_body,
                                 start_date, end_date, status, budget)
                            VALUES (gen_random_uuid(), CAST(:fid AS uuid), CAST(:pid AS uuid), :title, :project_type, :funding_body,
                                    :start_date, :end_date, :status, :budget)
                        """), {
                            "fid": fac_id,
                            "pid": partner_id,
                            "title": row["title"],
                            "project_type": row["project_type"],
                            "funding_body": row.get("funding_body"),
                            "start_date": row["start_date"],
                            "end_date": row.get("end_date"),
                            "status": row.get("status", "active"),
                            "budget": row.get("budget"),
                        })
                        counts[target] = counts.get(target, 0) + 1

                    elif target == "fact_academic_network":
                        fac_id = next(iter(lk["faculty"].values()))
                        conn.execute(text("""
                            INSERT INTO fact_academic_network
                                (network_id, faculty_id, network_name, network_type, membership_start, membership_end, is_active)
                            VALUES (gen_random_uuid(), CAST(:fid AS uuid), :name, :type, :start, :end, :active)
                        """), {
                            "fid": fac_id,
                            "name": row["network_name"],
                            "type": row.get("network_type"),
                            "start": row.get("membership_start"),
                            "end": row.get("membership_end"),
                            "active": row.get("is_active", True),
                        })
                        counts[target] = counts.get(target, 0) + 1

            except Exception as exc:
                logger.warning(f"[DB Writer] Skip row ({target}): {exc}")
                counts.setdefault(f"_err_{target}", 0)
                counts[f"_err_{target}"] += 1

    return counts


# ── KPI summaries ──────────────────────────────────────────────────────────────
KPI_SQL = {
    "kpi_academic_summary": """
        INSERT INTO kpi_academic_summary
            (summary_id, faculty_id, academic_year, semester,
             total_students, success_rate, attendance_rate,
             dropout_rate, repetition_rate, avg_grade, progression_rate)
        SELECT
            gen_random_uuid(), s.faculty_id, e.academic_year, NULL,
            COUNT(DISTINCT e.student_id),
            ROUND(100.0 * COUNT(DISTINCT CASE WHEN e.status='completed_year' THEN e.student_id END)
                  / NULLIF(COUNT(DISTINCT e.student_id),0), 2),
            (SELECT ROUND(100.0*SUM(CASE WHEN a.status='present' THEN 1 ELSE 0 END)
                          /NULLIF(COUNT(*),0),2)
             FROM fact_attendance a JOIN dim_student ds ON ds.student_id=a.student_id
             WHERE ds.faculty_id=s.faculty_id AND a.academic_year=e.academic_year),
            ROUND(100.0*COUNT(DISTINCT CASE WHEN e.status='dropped_out' THEN e.student_id END)
                  /NULLIF(COUNT(DISTINCT e.student_id),0),2),
            (SELECT ROUND(100.0*COUNT(*) FILTER(WHERE is_repeat)/NULLIF(COUNT(*),0),2)
             FROM fact_grades g JOIN dim_student ds ON ds.student_id=g.student_id
             WHERE ds.faculty_id=s.faculty_id AND g.academic_year=e.academic_year),
            (SELECT ROUND(AVG(overall_score),2)
             FROM fact_grades g JOIN dim_student ds ON ds.student_id=g.student_id
             WHERE ds.faculty_id=s.faculty_id AND g.academic_year=e.academic_year),
            ROUND(100.0*COUNT(DISTINCT CASE WHEN e.progression_level>1 THEN e.student_id END)
                  /NULLIF(COUNT(DISTINCT e.student_id),0),2)
        FROM fact_enrollment e JOIN dim_student s ON s.student_id=e.student_id
        GROUP BY s.faculty_id, e.academic_year
        ON CONFLICT (faculty_id, academic_year, semester) DO UPDATE SET
            total_students=EXCLUDED.total_students,
            success_rate=EXCLUDED.success_rate,
            attendance_rate=EXCLUDED.attendance_rate,
            dropout_rate=EXCLUDED.dropout_rate,
            avg_grade=EXCLUDED.avg_grade,
            computed_at=NOW()
    """,
    "kpi_hr_summary": """
        INSERT INTO kpi_hr_summary
            (summary_id, faculty_id, academic_year, teaching_headcount,
             admin_headcount, total_headcount, absenteeism_rate, avg_training_hrs)
        SELECT
            gen_random_uuid(), s.faculty_id, '2024-2025',
            COUNT(*) FILTER(WHERE s.role_type='teaching'),
            COUNT(*) FILTER(WHERE s.role_type='administrative'),
            COUNT(*),
            (SELECT ROUND(AVG(a.absenteeism_rate),2)
             FROM fact_attendance_hr a JOIN dim_staff ds ON ds.staff_id=a.staff_id
             WHERE ds.faculty_id=s.faculty_id),
            (SELECT ROUND(AVG(t.hours),2)
             FROM fact_training t JOIN dim_staff ds ON ds.staff_id=t.staff_id
             WHERE ds.faculty_id=s.faculty_id)
        FROM dim_staff s
        WHERE s.is_active=TRUE
        GROUP BY s.faculty_id
        ON CONFLICT (faculty_id, academic_year) DO UPDATE SET
            teaching_headcount=EXCLUDED.teaching_headcount,
            admin_headcount=EXCLUDED.admin_headcount,
            total_headcount=EXCLUDED.total_headcount,
            absenteeism_rate=EXCLUDED.absenteeism_rate,
            avg_training_hrs=EXCLUDED.avg_training_hrs,
            computed_at=NOW()
    """,
    "kpi_finance_summary": """
        INSERT INTO kpi_finance_summary
            (summary_id, faculty_id, fiscal_year,
             total_allocated, total_consumed, execution_rate)
        SELECT
            gen_random_uuid(), faculty_id, fiscal_year,
            SUM(allocated_amount), SUM(consumed_amount),
            ROUND(100.0*SUM(consumed_amount)/NULLIF(SUM(allocated_amount),0),2)
        FROM fact_budget
        GROUP BY faculty_id, fiscal_year
        ON CONFLICT (faculty_id, fiscal_year) DO UPDATE SET
            total_allocated=EXCLUDED.total_allocated,
            total_consumed=EXCLUDED.total_consumed,
            execution_rate=EXCLUDED.execution_rate,
            computed_at=NOW()
    """,
    "kpi_research_summary": """
        INSERT INTO kpi_research_summary
            (summary_id, faculty_id, year, publication_count,
             intl_pub_count, active_projects, total_funding)
        SELECT
            gen_random_uuid(), faculty_id, publication_year,
            COUNT(*), COUNT(*) FILTER(WHERE is_international),
            (SELECT COUNT(*) FROM fact_research_project rp
             WHERE rp.faculty_id=p.faculty_id AND rp.status='active'),
            (SELECT COALESCE(SUM(funding_amount),0) FROM fact_research_project rp
             WHERE rp.faculty_id=p.faculty_id)
        FROM fact_publication p
        GROUP BY faculty_id, publication_year
        ON CONFLICT (faculty_id, year) DO UPDATE SET
            publication_count=EXCLUDED.publication_count,
            intl_pub_count=EXCLUDED.intl_pub_count,
            active_projects=EXCLUDED.active_projects,
            total_funding=EXCLUDED.total_funding,
            computed_at=NOW()
    """,
    "kpi_employment_summary": """
        INSERT INTO kpi_employment_summary
            (summary_id, faculty_id, cohort_year, survey_year,
             total_graduates, employability_rate, avg_days_to_hire,
             national_partner_rate, intl_partner_rate, field_match_rate)
        SELECT
            gen_random_uuid(), s.faculty_id, g.graduation_year, e.survey_year,
            COUNT(DISTINCT g.graduate_id),
            ROUND(100.0 * COUNT(DISTINCT CASE WHEN e.employed_within_12m THEN e.graduate_id END)
                  / NULLIF(COUNT(DISTINCT g.graduate_id),0), 2),
            ROUND(AVG(e.days_to_employment), 0),
            (SELECT ROUND(100.0 * COUNT(*) FILTER (WHERE NOT is_international) / NULLIF(COUNT(*),0), 2)
             FROM dim_employer_partner WHERE faculty_id = s.faculty_id),
            (SELECT ROUND(100.0 * COUNT(*) FILTER (WHERE is_international) / NULLIF(COUNT(*),0), 2)
             FROM dim_employer_partner WHERE faculty_id = s.faculty_id),
            ROUND(100.0 * COUNT(DISTINCT CASE WHEN e.is_field_related THEN e.graduate_id END)
                  / NULLIF(COUNT(DISTINCT e.graduate_id), 0), 2)
        FROM fact_employment_outcome e
        JOIN dim_graduate g ON g.graduate_id = e.graduate_id
        JOIN dim_student s ON s.student_id = g.student_id
        GROUP BY s.faculty_id, g.graduation_year, e.survey_year
        ON CONFLICT (faculty_id, cohort_year, survey_year) DO UPDATE SET
            total_graduates=EXCLUDED.total_graduates,
            employability_rate=EXCLUDED.employability_rate,
            avg_days_to_hire=EXCLUDED.avg_days_to_hire,
            national_partner_rate=EXCLUDED.national_partner_rate,
            intl_partner_rate=EXCLUDED.intl_partner_rate,
            field_match_rate=EXCLUDED.field_match_rate,
            computed_at=NOW()
    """,
    "kpi_esg_summary": """
        INSERT INTO kpi_esg_summary
            (summary_id, faculty_id, year, total_energy_kwh, total_co2_kg,
             recycling_rate, green_commute_pct, accessibility_index)
        SELECT
            gen_random_uuid(), 
            energy.faculty_id, 
            energy.y,
            energy.tot_kwh, 
            energy.tot_co2,
            (SELECT ROUND(AVG(recycling_rate), 2) FROM fact_waste w JOIN dim_facility df ON df.facility_id=w.facility_id
             WHERE df.faculty_id=energy.faculty_id AND EXTRACT(YEAR FROM w.month)=energy.y),
            (SELECT ROUND(100.0 * SUM(respondent_count) FILTER (WHERE is_sustainable) / NULLIF(SUM(respondent_count),0), 2)
             FROM fact_mobility m WHERE m.faculty_id=energy.faculty_id AND m.survey_year=energy.y),
            (SELECT ROUND(AVG(accessibility_score), 2) FROM dim_facility df WHERE df.faculty_id=energy.faculty_id)
        FROM (
            SELECT f.faculty_id, EXTRACT(YEAR FROM e.month)::INT as y, SUM(e.total_kwh) as tot_kwh, SUM(e.co2_kg) as tot_co2
            FROM fact_energy e
            JOIN dim_facility f ON f.facility_id = e.facility_id
            GROUP BY f.faculty_id, EXTRACT(YEAR FROM e.month)
        ) energy
        ON CONFLICT (faculty_id, year) DO UPDATE SET
            total_energy_kwh=EXCLUDED.total_energy_kwh,
            total_co2_kg=EXCLUDED.total_co2_kg,
            recycling_rate=EXCLUDED.recycling_rate,
            green_commute_pct=EXCLUDED.green_commute_pct,
            accessibility_index=EXCLUDED.accessibility_index,
            computed_at=NOW()
    """,
    "kpi_infra_summary": """
        INSERT INTO kpi_infra_summary
            (summary_id, faculty_id, semester, occupancy_rate, it_availability_rate,
             equipment_condition_good_pct, active_works, maintenance_backlog)
        SELECT
            gen_random_uuid(), f.faculty_id, 'S1',
            (SELECT ROUND(100.0 * COUNT(*) FILTER (WHERE is_occupied) / NULLIF(COUNT(*),0), 2)
             FROM fact_room_usage u JOIN dim_room r ON r.room_id=u.room_id JOIN dim_facility df ON df.facility_id=r.facility_id
             WHERE df.faculty_id=f.faculty_id),
            (SELECT ROUND(100.0 * COUNT(*) FILTER (WHERE is_available) / NULLIF(COUNT(*),0), 2)
             FROM fact_it_equipment it JOIN dim_facility df ON df.facility_id=it.facility_id
             WHERE df.faculty_id=f.faculty_id),
            (SELECT ROUND(100.0 * COUNT(*) FILTER (WHERE condition IN ('new','good')) / NULLIF(COUNT(*),0), 2)
             FROM fact_it_equipment it JOIN dim_facility df ON df.facility_id=it.facility_id
             WHERE df.faculty_id=f.faculty_id),
            (SELECT COUNT(*) FROM fact_maintenance_work w JOIN dim_facility df ON df.facility_id=w.facility_id
             WHERE df.faculty_id=f.faculty_id AND w.status='in_progress'),
            (SELECT COUNT(*) FROM fact_maintenance_work w JOIN dim_facility df ON df.facility_id=w.facility_id
             WHERE df.faculty_id=f.faculty_id AND w.status IN ('planned','delayed'))
        FROM dim_faculty f
        ON CONFLICT (faculty_id, semester) DO UPDATE SET
            occupancy_rate=EXCLUDED.occupancy_rate,
            it_availability_rate=EXCLUDED.it_availability_rate,
            equipment_condition_good_pct=EXCLUDED.equipment_condition_good_pct,
            active_works=EXCLUDED.active_works,
            maintenance_backlog=EXCLUDED.maintenance_backlog,
            computed_at=NOW()
    """,
    "kpi_partnership_summary": """
        INSERT INTO kpi_partnership_summary
            (summary_id, faculty_id, academic_year, active_agreements,
             students_outgoing, students_incoming, intl_projects, network_size)
        SELECT
            gen_random_uuid(), f.faculty_id, '2024-2025',
            (SELECT COUNT(*) FROM fact_agreement a WHERE a.faculty_id=f.faculty_id AND a.status='active'),
            (SELECT COUNT(*) FROM fact_student_mobility m JOIN dim_student s ON s.student_id=m.student_id
             WHERE s.faculty_id=f.faculty_id AND m.direction='outgoing'),
            (SELECT COUNT(*) FROM fact_student_mobility m JOIN dim_student s ON s.student_id=m.student_id
             WHERE s.faculty_id=f.faculty_id AND m.direction='incoming'),
            (SELECT COUNT(*) FROM fact_intl_project ip WHERE ip.faculty_id=f.faculty_id AND ip.status='active'),
            (SELECT COUNT(*) FROM fact_academic_network n WHERE n.faculty_id=f.faculty_id AND n.is_active)
        FROM dim_faculty f
        ON CONFLICT (faculty_id, academic_year) DO UPDATE SET
            active_agreements=EXCLUDED.active_agreements,
            students_outgoing=EXCLUDED.students_outgoing,
            students_incoming=EXCLUDED.students_incoming,
            intl_projects=EXCLUDED.intl_projects,
            network_size=EXCLUDED.network_size,
            computed_at=NOW()
    """,
}



def compute_kpi_summaries(engine: Engine) -> dict[str, str]:
    results = {}
    with engine.begin() as conn:
        for kpi_table, sql in KPI_SQL.items():
            try:
                conn.execute(text(sql))
                results[kpi_table] = "OK"
                logger.success(f"[DB Writer] KPI computed: {kpi_table}")
            except Exception as e:
                results[kpi_table] = f"ERROR: {e}"
                logger.error(f"[DB Writer] KPI failed {kpi_table}: {e}")
    return results


def row_counts(engine: Engine) -> list[dict]:
    tables = [
        "dim_faculty","dim_department","dim_program","dim_course","dim_student",
        "dim_staff","dim_researcher","dim_academic_year","dim_budget_category",
        "dim_graduate","dim_employer_partner","dim_facility","dim_room","dim_partner_institution",
        "fact_grades","fact_enrollment","fact_attendance","fact_attendance_hr",
        "fact_training","fact_budget","fact_publication","fact_research_project",
        "fact_energy","fact_waste","fact_mobility","fact_room_usage","fact_it_equipment",
        "fact_maintenance_work","fact_employment_outcome","fact_agreement",
        "fact_student_mobility","fact_intl_project","fact_academic_network",
        "kpi_academic_summary","kpi_hr_summary","kpi_finance_summary","kpi_research_summary",
        "kpi_employment_summary","kpi_esg_summary","kpi_infra_summary","kpi_partnership_summary",
    ]

    rows = []
    with engine.connect() as conn:
        for tbl in tables:
            try:
                n = conn.execute(text(f"SELECT COUNT(*) FROM {tbl}")).scalar()
                rows.append({"table": tbl, "rows": n})
            except Exception:
                rows.append({"table": tbl, "rows": "ERROR"})
    return rows
