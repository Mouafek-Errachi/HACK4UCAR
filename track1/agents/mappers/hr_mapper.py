"""
hr_mapper.py — Layer 3
Maps extracted tables → dim_staff, fact_attendance_hr, fact_training, fact_teaching_load
"""
from loguru import logger
from .base_mapper import (
    to_float, to_int, to_bool, to_date, normalise_year,
    map_enum, ROLE_MAP, CONTRACT_MAP, TRAINING_TYPE_MAP,
    normalize_header, normalize_row_keys, resolve_header_mapping, get_by_field,
)


def detect(extraction: dict) -> bool:
    keywords = {
        "matricule", "nomcomplet", "fonction", "recrutement", "contrat",
        "formation", "absence", "charge", "employeeid", "employeename",
        "schoolname", "departmentlabel", "contractkind", "dateembauche",
    }
    for tbl in extraction.get("tables", []):
        hdrs = {normalize_header(h) for h in tbl.get("original_headers", [])}
        if hdrs & keywords:
            return True
    return False


def map_staff(table: dict) -> list[dict]:
    header_map = resolve_header_mapping(
        table.get("original_headers", []),
        {
            "code": ["matricule", "staff_code", "employee_id", "employee id"],
            "name": ["nom complet", "nom", "full_name", "employee_name", "employee name"],
            "dept": ["departement", "department", "dept_name", "department label", "school name"],
            "role": ["fonction", "role", "role_type"],
            "contract": ["type contrat", "contrat", "contract_type", "contract kind"],
            "hire_date": ["date recrutement", "hire_date", "date embauche"],
            "grade": ["grade"],
            "active": ["actif", "active", "is_active", "active?"],
        },
        domain="hr-staff",
    )

    rows = []
    for r in table.get("rows", []):
        keys = normalize_row_keys(r)
        code = str(get_by_field(keys, header_map, "code", "")).strip()
        name = str(get_by_field(keys, header_map, "name", "")).strip()
        if not code or not name:
            continue
        dept = str(get_by_field(keys, header_map, "dept", "")).strip()
        raw_role = str(get_by_field(keys, header_map, "role", "teaching")).strip()
        role    = map_enum(raw_role, ROLE_MAP, default="teaching")
        raw_ct = str(get_by_field(keys, header_map, "contract", "permanent")).strip()
        contract= map_enum(raw_ct, CONTRACT_MAP, default="permanent")
        hire = to_date(get_by_field(keys, header_map, "hire_date", ""))
        grade = str(get_by_field(keys, header_map, "grade", "")).strip() or None
        active = to_bool(get_by_field(keys, header_map, "active", "Oui"))
        rows.append({
            "_target": "dim_staff",
            "staff_code": code,
            "full_name": name,
            "_dept_name": dept,
            "role_type": role,
            "contract_type": contract,
            "hire_date": hire or "2010-01-01",
            "grade": grade,
            "is_active": active if active is not None else True,
        })
    return rows


def map_hr_attendance(table: dict) -> list[dict]:
    header_map = resolve_header_mapping(
        table.get("original_headers", []),
        {
            "code": ["matricule", "staff_code", "employee_id"],
            "month": ["mois", "month"],
            "working_days": ["jours travail", "working_days"],
            "days_absent": ["jours absent", "days_absent"],
            "days_present": ["jours present", "days_present"],
            "reason": ["raison", "absence_reason"],
        },
        domain="hr-attendance",
    )

    rows = []
    for r in table.get("rows", []):
        keys = normalize_row_keys(r)
        code = str(get_by_field(keys, header_map, "code", "")).strip()
        month = to_date(get_by_field(keys, header_map, "month", ""))
        if not code or not month:
            continue
        work = to_int(get_by_field(keys, header_map, "working_days", 22)) or 22
        absent = to_int(get_by_field(keys, header_map, "days_absent", 0)) or 0
        pres = to_int(get_by_field(keys, header_map, "days_present", "")) or (work - absent)
        reason_raw = str(get_by_field(keys, header_map, "reason", "")).strip().lower()
        valid_reasons = {"sick","personal","training","official","unjustified","remote","other",""}
        reason = reason_raw if reason_raw in valid_reasons else "other"
        rows.append({
            "_target": "fact_attendance_hr",
            "_staff_code": code,
            "month": month,
            "working_days": work,
            "days_present": pres,
            "days_absent": absent,
            "absence_reason": reason or None,
        })
    return rows


def map_training(table: dict) -> list[dict]:
    header_map = resolve_header_mapping(
        table.get("original_headers", []),
        {
            "code": ["matricule", "staff_code", "employee_id"],
            "training_name": ["formation", "training_name", "course_name"],
            "type": ["type", "training_type"],
            "hours": ["heures", "hours"],
            "completion_date": ["date fin", "completion_date"],
            "is_certified": ["certifie", "is_certified", "certified"],
            "academic_year": ["annee", "academic_year"],
            "provider": ["prestataire", "provider"],
        },
        domain="hr-training",
    )

    rows = []
    for r in table.get("rows", []):
        keys = normalize_row_keys(r)
        code = str(get_by_field(keys, header_map, "code", "")).strip()
        tname = str(get_by_field(keys, header_map, "training_name", "")).strip()
        if not code or not tname:
            continue
        raw_type = str(get_by_field(keys, header_map, "type", "other")).strip()
        ttype    = map_enum(raw_type, TRAINING_TYPE_MAP, default="other")
        hours = to_float(get_by_field(keys, header_map, "hours", 8)) or 8.0
        end_date = to_date(get_by_field(keys, header_map, "completion_date", ""))
        cert = to_bool(get_by_field(keys, header_map, "is_certified", "Non"))
        year = normalise_year(get_by_field(keys, header_map, "academic_year", "2024-2025"))
        rows.append({
            "_target": "fact_training",
            "_staff_code": code,
            "training_name": tname,
            "type": ttype,
            "provider": str(get_by_field(keys, header_map, "provider", "")).strip() or None,
            "hours": hours,
            "completion_date": end_date or "2024-06-30",
            "is_certified": cert if cert is not None else False,
            "academic_year": year,
        })
    return rows


def map(extraction: dict) -> list[dict]:
    output = []
    for tbl in extraction.get("tables", []):
        hdrs_lower = [normalize_header(h) for h in tbl.get("original_headers", [])]
        if (
            "fonction" in hdrs_lower or "typecontrat" in hdrs_lower or "contracttype" in hdrs_lower or
            "employeeid" in hdrs_lower or "employeename" in hdrs_lower or "contractkind" in hdrs_lower or
            "dateembauche" in hdrs_lower or "schoolname" in hdrs_lower or "departmentlabel" in hdrs_lower
        ):
            mapped = map_staff(tbl)
            logger.info(f"[HR Mapper] staff table → {len(mapped)} rows")
            output.extend(mapped)
        elif "jourstravail" in hdrs_lower or "joursabsent" in hdrs_lower or "workingdays" in hdrs_lower:
            mapped = map_hr_attendance(tbl)
            logger.info(f"[HR Mapper] HR attendance table → {len(mapped)} rows")
            output.extend(mapped)
        elif "formation" in hdrs_lower or "heures" in hdrs_lower:
            mapped = map_training(tbl)
            logger.info(f"[HR Mapper] training table → {len(mapped)} rows")
            output.extend(mapped)
    return output
