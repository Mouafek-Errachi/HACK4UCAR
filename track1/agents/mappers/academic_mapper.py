"""
academic_mapper.py — Layer 3
Maps extracted tables → dim_student, fact_grades, fact_enrollment, fact_attendance
"""
from loguru import logger
from .base_mapper import (
    to_float, to_int, to_date, normalise_year,
    map_enum, ATTENDANCE_MAP, STATUS_ENROLLMENT_MAP,
    normalize_header, normalize_row_keys, resolve_header_mapping, get_by_field,
)


def detect(extraction: dict) -> bool:
    """Return True if any table looks like grades/enrollment data."""
    keywords = {"matricule", "note", "grade", "score", "etudiant", "inscrit", "presence", "seance"}
    for tbl in extraction.get("tables", []):
        hdrs = {normalize_header(h) for h in tbl.get("original_headers", [])}
        if hdrs & keywords:
            return True
    return False


def map_grades(table: dict) -> list[dict]:
    """Map a grades table → list of fact_grades candidate rows."""
    header_map = resolve_header_mapping(
        table.get("original_headers", []),
        {
            "student_code": ["matricule", "code etudiant", "student_matricule", "student_code"],
            "course_code": ["code matiere", "matiere", "course_code", "course"],
            "midterm": ["note ds", "ds", "midterm_score"],
            "final": ["note exam", "exam", "note finale", "final_score"],
            "cc": ["note cc", "cc", "controle continu", "continuous_score"],
            "mention": ["mention", "result"],
        },
        domain="academic-grades",
    )

    rows = []
    for r in table.get("rows", []):
        keys = normalize_row_keys(r)
        student_code = str(get_by_field(keys, header_map, "student_code", "")).strip()
        course_code = str(get_by_field(keys, header_map, "course_code", "")).strip()
        if not student_code or not course_code:
            continue
        midterm = to_float(get_by_field(keys, header_map, "midterm", ""))
        final = to_float(get_by_field(keys, header_map, "final", ""))
        cc = to_float(get_by_field(keys, header_map, "cc", ""))
        mention = str(get_by_field(keys, header_map, "mention", "")).strip().lower()
        is_pass  = mention in ("admis","passé","validé") if mention else None
        rows.append({
            "_target": "fact_grades",
            "_student_code": student_code,
            "_course_code": course_code,
            "semester": "S1",
            "academic_year": "2024-2025",
            "midterm_score": midterm,
            "final_score": final,
            "continuous_score": cc,
            "grade_letter": None,
            "is_pass": is_pass,
            "is_repeat": False,
            "attempt_number": 1,
        })
    return rows


def map_enrollment(table: dict) -> list[dict]:
    """Map an enrollment table → list of fact_enrollment + dim_student candidates."""
    header_map = resolve_header_mapping(
        table.get("original_headers", []),
        {
            "student_code": ["matricule", "student_matricule", "student_code", "code_etudiant"],
            "full_name": ["nom complet", "nom", "full_name", "student_name"],
            "program_name": ["programme", "program", "program_name"],
            "level": ["niveau", "level", "annee etude", "progression_level"],
            "status": ["statut", "status", "enrollment_status"],
            "gpa": ["gpa", "moyenne", "average"],
            "academic_year": ["annee acad", "academic_year", "annee universitaire"],
        },
        domain="academic-enrollment",
    )

    rows = []
    for r in table.get("rows", []):
        keys = normalize_row_keys(r)
        student_code = str(get_by_field(keys, header_map, "student_code", "")).strip()
        full_name = str(get_by_field(keys, header_map, "full_name", "")).strip()
        if not student_code:
            continue
        prog_name = str(get_by_field(keys, header_map, "program_name", "")).strip()
        level = to_int(get_by_field(keys, header_map, "level", 1) or 1)
        raw_status = str(get_by_field(keys, header_map, "status", "enrolled")).strip() or "enrolled"
        status = map_enum(raw_status, STATUS_ENROLLMENT_MAP, default="enrolled")
        gpa = to_float(get_by_field(keys, header_map, "gpa", ""))
        year = normalise_year(get_by_field(keys, header_map, "academic_year", "2024-2025") or "2024-2025")
        rows.append({
            "_target": "fact_enrollment",
            "_student_code": student_code,
            "_student_name": full_name,
            "_program_name": prog_name,
            "academic_year": year,
            "status": status,
            "progression_level": level or 1,
            "gpa": gpa,
        })
    return rows


def map_attendance(table: dict) -> list[dict]:
    """Map a presence/attendance table → list of fact_attendance candidates."""
    header_map = resolve_header_mapping(
        table.get("original_headers", []),
        {
            "student_code": ["matricule", "student_matricule", "student_code"],
            "course_code": ["code cours", "matiere", "course_code"],
            "session_date": ["date seance", "date", "session_date"],
            "status": ["statut", "presence", "attendance_status"],
            "slot": ["creneau", "slot"],
        },
        domain="academic-attendance",
    )

    rows = []
    for r in table.get("rows", []):
        keys = normalize_row_keys(r)
        student_code = str(get_by_field(keys, header_map, "student_code", "")).strip()
        course_code = str(get_by_field(keys, header_map, "course_code", "")).strip()
        session_date = to_date(get_by_field(keys, header_map, "session_date", ""))
        if not student_code or not session_date:
            continue
        raw_status = str(get_by_field(keys, header_map, "status", "present")).strip() or "present"
        status = map_enum(raw_status, ATTENDANCE_MAP, default="present")
        rows.append({
            "_target": "fact_attendance",
            "_student_code": student_code,
            "_course_code": course_code or "INFO101",
            "session_date": session_date,
            "slot": str(get_by_field(keys, header_map, "slot", "AM1")).strip() or "AM1",
            "status": status,
            "academic_year": "2024-2025",
        })
    return rows


def map(extraction: dict) -> list[dict]:
    """Entry point — dispatch all tables to sub-mappers."""
    output = []
    for tbl in extraction.get("tables", []):
        hdrs_norm = {normalize_header(h) for h in tbl.get("original_headers", [])}
        if any(k in hdrs_norm for k in ("noteds", "noteexam", "notecc", "mention")):
            mapped = map_grades(tbl)
            logger.info(f"[Academic Mapper] grades table → {len(mapped)} rows")
            output.extend(mapped)
        elif any(k in hdrs_norm for k in (
            "statut", "status", "enrollmentstatus", "gpa", "niveau", "level",
            "progressionlevel", "programme", "program", "programname",
            "anneeuniversitaire", "academicyear", "moyenne", "studentcode", "matricule"
        )):
            mapped = map_enrollment(tbl)
            logger.info(f"[Academic Mapper] enrollment table → {len(mapped)} rows")
            output.extend(mapped)
        elif any(k in hdrs_norm for k in ("dateseance", "creneau", "presence")):
            mapped = map_attendance(tbl)
            logger.info(f"[Academic Mapper] attendance table → {len(mapped)} rows")
            output.extend(mapped)
    return output
