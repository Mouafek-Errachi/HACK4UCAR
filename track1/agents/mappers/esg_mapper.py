"""ESG/CSR domain mapper."""
from __future__ import annotations

import re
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
)


def _first_match(headers: set[str], candidates: tuple[str, ...]) -> bool:
    return any(c in headers for c in candidates)


def _month_start(value: Any) -> str | None:
    if value is None or str(value).strip() == "":
        return None
    s = str(value).strip()
    if re.match(r"^\d{4}-\d{2}$", s):
        return f"{s}-01"
    if re.match(r"^\d{2}/\d{4}$", s):
        month, year = s.split("/")
        return f"{year}-{month}-01"
    if re.match(r"^\d{4}/\d{2}$", s):
        year, month = s.split("/")
        return f"{year}-{month}-01"
    dt = to_date(s)
    if dt:
        return dt[:8] + "01"
    return None


def _stable_facility_type(value: Any) -> str:
    raw = str(value or "building").strip().lower()
    mapping = {
        "building": "building",
        "bldg": "building",
        "campus": "building",
        "lab": "lab",
        "laboratory": "lab",
        "library": "library",
        "sports": "sports",
        "sport": "sports",
        "admin": "admin",
        "administration": "admin",
        "office": "admin",
        "parking": "parking",
        "outdoor": "outdoor",
    }
    return mapping.get(raw, "building")


def detect_esg(extraction: dict) -> bool:
    for tbl in extraction.get("tables", []):
        hdrs = {normalize_header(h) for h in tbl.get("original_headers", [])}
        if _first_match(hdrs, (
            "electricitykwh", "gaskwh", "solarkwh", "co2kg", "wastekg", "recycledkg",
            "compostedkg", "hazardouskg", "transportmode", "respondenttype", "accessibilityscore",
            "facility", "area", "parking", "wheelchair", "elevator", "energy", "waste", "mobility",
        )):
            return True
    return False


def map_esg(extraction: dict) -> list[dict]:
    output: list[dict] = []
    for tbl in extraction.get("tables", []):
        hdrs = {normalize_header(h) for h in tbl.get("original_headers", [])}

        if _first_match(hdrs, ("facility", "facilityname", "building", "area", "accessibility", "parking", "wheelchair", "elevator")):
            header_map = resolve_header_mapping(
                tbl.get("original_headers", []),
                {
                    "name": ["facility_name", "facility", "name", "building_name"],
                    "type": ["type", "facility_type", "building_type"],
                    "area": ["area_sqm", "area", "surface"],
                    "year": ["construction_year", "year", "built_year"],
                    "accessibility": ["accessibility_score", "accessibility", "accessibilityindex"],
                    "elevator": ["has_elevator", "elevator"],
                    "wheelchair": ["wheelchair_access", "wheelchair"],
                    "parking": ["parking_spaces", "parking"],
                },
                domain="esg-facility",
            )
            rows = []
            for r in tbl.get("rows", []):
                keys = normalize_row_keys(r)
                name = str(get_by_field(keys, header_map, "name", "Main Campus")).strip() or "Main Campus"
                rows.append({
                    "_target": "dim_facility",
                    "name": name,
                    "type": _stable_facility_type(get_by_field(keys, header_map, "type", "building")),
                    "area_sqm": to_int(get_by_field(keys, header_map, "area", None)),
                    "construction_year": to_int(get_by_field(keys, header_map, "year", None)),
                    "accessibility_score": to_float(get_by_field(keys, header_map, "accessibility", None)),
                    "has_elevator": to_bool(get_by_field(keys, header_map, "elevator", False)) or False,
                    "wheelchair_access": to_bool(get_by_field(keys, header_map, "wheelchair", False)) or False,
                    "parking_spaces": to_int(get_by_field(keys, header_map, "parking", None)),
                })
            if rows:
                logger.info(f"[ESG Mapper] facility table → {len(rows)} rows")
                output.extend(rows)

        if _first_match(hdrs, ("electricitykwh", "gaskwh", "solarkwh", "co2kg", "energy", "month")):
            header_map = resolve_header_mapping(
                tbl.get("original_headers", []),
                {
                    "facility": ["facility", "facility_name", "building"],
                    "month": ["month", "date", "reading_month"],
                    "electricity": ["electricity_kwh", "electricity", "electricity usage"],
                    "gas": ["gas_kwh", "gas", "gas usage"],
                    "solar": ["solar_kwh", "solar"],
                    "co2": ["co2_kg", "co2", "carbon"],
                    "cost": ["cost_tnd", "cost", "amount"],
                },
                domain="esg-energy",
            )
            rows = []
            for r in tbl.get("rows", []):
                keys = normalize_row_keys(r)
                month = _month_start(get_by_field(keys, header_map, "month", ""))
                if not month:
                    continue
                rows.append({
                    "_target": "fact_energy",
                    "_facility_name": str(get_by_field(keys, header_map, "facility", "Main Campus")).strip() or "Main Campus",
                    "month": month,
                    "electricity_kwh": to_float(get_by_field(keys, header_map, "electricity", 0)) or 0.0,
                    "gas_kwh": to_float(get_by_field(keys, header_map, "gas", 0)) or 0.0,
                    "solar_kwh": to_float(get_by_field(keys, header_map, "solar", 0)) or 0.0,
                    "co2_kg": to_float(get_by_field(keys, header_map, "co2", None)),
                    "cost_tnd": to_float(get_by_field(keys, header_map, "cost", None)),
                })
            if rows:
                logger.info(f"[ESG Mapper] energy table → {len(rows)} rows")
                output.extend(rows)

        if _first_match(hdrs, ("wastekg", "recycledkg", "compostedkg", "hazardouskg", "recycling", "waste")):
            header_map = resolve_header_mapping(
                tbl.get("original_headers", []),
                {
                    "facility": ["facility", "facility_name", "building"],
                    "month": ["month", "date", "report_month"],
                    "total": ["total_waste_kg", "waste", "total"],
                    "recycled": ["recycled_kg", "recycled"],
                    "composted": ["composted_kg", "composted"],
                    "hazardous": ["hazardous_kg", "hazardous"],
                },
                domain="esg-waste",
            )
            rows = []
            for r in tbl.get("rows", []):
                keys = normalize_row_keys(r)
                month = _month_start(get_by_field(keys, header_map, "month", ""))
                if not month:
                    continue
                rows.append({
                    "_target": "fact_waste",
                    "_facility_name": str(get_by_field(keys, header_map, "facility", "Main Campus")).strip() or "Main Campus",
                    "month": month,
                    "total_waste_kg": to_float(get_by_field(keys, header_map, "total", 0)) or 0.0,
                    "recycled_kg": to_float(get_by_field(keys, header_map, "recycled", 0)) or 0.0,
                    "composted_kg": to_float(get_by_field(keys, header_map, "composted", 0)) or 0.0,
                    "hazardous_kg": to_float(get_by_field(keys, header_map, "hazardous", 0)) or 0.0,
                })
            if rows:
                logger.info(f"[ESG Mapper] waste table → {len(rows)} rows")
                output.extend(rows)

        if _first_match(hdrs, ("transportmode", "respondenttype", "surveyyear", "mobility", "commute")):
            header_map = resolve_header_mapping(
                tbl.get("original_headers", []),
                {
                    "survey_year": ["survey_year", "year", "academic_year"],
                    "respondent_type": ["respondent_type", "type", "group"],
                    "transport_mode": ["transport_mode", "mode", "transport"],
                    "count": ["respondent_count", "count", "number"],
                },
                domain="esg-mobility",
            )
            rows = []
            for r in tbl.get("rows", []):
                keys = normalize_row_keys(r)
                rows.append({
                    "_target": "fact_mobility",
                    "_faculty_name": str(get_by_field(keys, header_map, "faculty", "Main Campus")).strip() or "Main Campus",
                    "survey_year": to_int(get_by_field(keys, header_map, "survey_year", 2024)) or 2024,
                    "respondent_type": map_enum(str(get_by_field(keys, header_map, "respondent_type", "student")).strip(), {
                        "student": "student",
                        "staff": "staff",
                        "admin": "admin",
                        "administrative": "admin",
                    }, default="student"),
                    "transport_mode": str(get_by_field(keys, header_map, "transport_mode", "other")).strip() or "other",
                    "respondent_count": to_int(get_by_field(keys, header_map, "count", 1)) or 1,
                })
            if rows:
                logger.info(f"[ESG Mapper] mobility table → {len(rows)} rows")
                output.extend(rows)

    return output
