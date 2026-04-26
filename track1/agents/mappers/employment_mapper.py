"""Employment domain mapper."""
from __future__ import annotations

from datetime import date
from typing import Any

from loguru import logger

from .base_mapper import (
    map_enum,
    normalize_header,
    normalize_row_keys,
    resolve_header_mapping,
    get_by_field,
    to_bool,
    to_float,
    to_int,
    to_date,
    normalise_year,
)


def _first_match(headers: set[str], candidates: tuple[str, ...]) -> bool:
    return any(c in headers for c in candidates)


def detect_employment(extraction: dict) -> bool:
    for tbl in extraction.get("tables", []):
        hdrs = {normalize_header(h) for h in tbl.get("original_headers", [])}
        if _first_match(hdrs, (
            "graduationyear", "graduationdate", "employedwithin6m", "days_to_employment",
            "employername", "employertype", "partnername", "mobility", "outcome",
        )):
            return True
    return False


def map_employment(extraction: dict) -> list[dict]:
    output: list[dict] = []
    for tbl in extraction.get("tables", []):
        hdrs = {normalize_header(h) for h in tbl.get("original_headers", [])}

        if _first_match(hdrs, ("graduationyear", "graduationdate", "finalgpa", "graduate", "graduated")):
            header_map = resolve_header_mapping(
                tbl.get("original_headers", []),
                {
                    "student_code": ["student_code", "matricule", "student"],
                    "graduation_year": ["graduation_year", "year", "cohort_year"],
                    "program_name": ["program_name", "programme", "program"],
                    "final_gpa": ["final_gpa", "gpa", "average"],
                    "graduation_date": ["graduation_date", "date"],
                },
                domain="employment-graduates",
            )
            rows = []
            for r in tbl.get("rows", []):
                keys = normalize_row_keys(r)
                student_code = str(get_by_field(keys, header_map, "student_code", "")).strip()
                if not student_code:
                    continue
                grad_year_raw = get_by_field(keys, header_map, "graduation_year", 2024)
                grad_year = to_int(grad_year_raw) or to_int(normalise_year(grad_year_raw)[:4]) or 2024
                rows.append({
                    "_target": "dim_graduate",
                    "_student_code": student_code,
                    "graduation_year": grad_year,
                    "_program_name": str(get_by_field(keys, header_map, "program_name", "")).strip() or None,
                    "final_gpa": to_float(get_by_field(keys, header_map, "final_gpa", None)),
                    "graduation_date": to_date(get_by_field(keys, header_map, "graduation_date", "")),
                })
            if rows:
                logger.info(f"[Employment Mapper] graduate table → {len(rows)} rows")
                output.extend(rows)

        if _first_match(hdrs, ("employedwithin6m", "employedwithin12m", "days_to_employment", "employername", "salaryrange", "fieldmatch")):
            header_map = resolve_header_mapping(
                tbl.get("original_headers", []),
                {
                    "graduate_code": ["graduate_code", "student_code", "matricule"],
                    "survey_year": ["survey_year", "year"],
                    "employed_6m": ["employed_within_6m", "employed6m"],
                    "employed_12m": ["employed_within_12m", "employed12m"],
                    "days": ["days_to_employment", "days"],
                    "employer_name": ["employer_name", "company", "partner_name"],
                    "employer_sector": ["employer_sector", "sector"],
                    "employer_country": ["employer_country", "country"],
                    "employment_type": ["employment_type", "job_type"],
                    "salary_range": ["salary_range", "salary"],
                    "field_related": ["is_field_related", "field_match"],
                },
                domain="employment-outcome",
            )
            rows = []
            for r in tbl.get("rows", []):
                keys = normalize_row_keys(r)
                graduate_code = str(get_by_field(keys, header_map, "graduate_code", "")).strip()
                if not graduate_code:
                    continue
                rows.append({
                    "_target": "fact_employment_outcome",
                    "_graduate_code": graduate_code,
                    "survey_year": to_int(get_by_field(keys, header_map, "survey_year", 2024)) or 2024,
                    "employed_within_6m": to_bool(get_by_field(keys, header_map, "employed_6m", None)),
                    "employed_within_12m": to_bool(get_by_field(keys, header_map, "employed_12m", None)),
                    "days_to_employment": to_int(get_by_field(keys, header_map, "days", None)),
                    "employer_name": str(get_by_field(keys, header_map, "employer_name", "")).strip() or None,
                    "employer_sector": str(get_by_field(keys, header_map, "employer_sector", "")).strip() or None,
                    "employer_country": str(get_by_field(keys, header_map, "employer_country", "")).strip() or None,
                    "employment_type": map_enum(str(get_by_field(keys, header_map, "employment_type", "unemployed")).strip(), {
                        "permanent": "permanent",
                        "fixed_term": "fixed_term",
                        "self_employed": "self_employed",
                        "public": "public",
                        "internship": "internship",
                        "unemployed": "unemployed",
                        "further_study": "further_study",
                        "student": "further_study",
                    }, default="unemployed"),
                    "salary_range": str(get_by_field(keys, header_map, "salary_range", "")).strip() or None,
                    "is_field_related": to_bool(get_by_field(keys, header_map, "field_related", None)),
                })
            if rows:
                logger.info(f"[Employment Mapper] outcome table → {len(rows)} rows")
                output.extend(rows)

        if _first_match(hdrs, ("partnername", "agreement", "sector", "company", "employer")):
            header_map = resolve_header_mapping(
                tbl.get("original_headers", []),
                {
                    "partner_name": ["partner_name", "employer_name", "company", "institution"],
                    "country": ["country", "partner_country"],
                    "international": ["is_international", "international"],
                    "sector": ["sector"],
                    "start_date": ["agreement_start", "start_date"],
                    "end_date": ["agreement_end", "end_date"],
                    "agreement_type": ["agreement_type", "type"],
                },
                domain="employment-partner",
            )
            rows = []
            for r in tbl.get("rows", []):
                keys = normalize_row_keys(r)
                partner_name = str(get_by_field(keys, header_map, "partner_name", "")).strip()
                if not partner_name:
                    continue
                rows.append({
                    "_target": "dim_employer_partner",
                    "partner_name": partner_name,
                    "country": str(get_by_field(keys, header_map, "country", "Tunisia")).strip() or "Tunisia",
                    "is_international": to_bool(get_by_field(keys, header_map, "international", False)) or False,
                    "sector": str(get_by_field(keys, header_map, "sector", "")).strip() or None,
                    "agreement_start": to_date(get_by_field(keys, header_map, "start_date", "")),
                    "agreement_end": to_date(get_by_field(keys, header_map, "end_date", "")),
                    "agreement_type": str(get_by_field(keys, header_map, "agreement_type", "")).strip() or None,
                })
            if rows:
                logger.info(f"[Employment Mapper] partner table → {len(rows)} rows")
                output.extend(rows)

    return output
