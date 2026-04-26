"""Infrastructure domain mapper."""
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
)


def _first_match(headers: set[str], candidates: tuple[str, ...]) -> bool:
    return any(c in headers for c in candidates)


def _stable_room_type(value: Any) -> str:
    raw = str(value or "classroom").strip().lower()
    mapping = {
        "lecture hall": "lecture_hall",
        "lecture_hall": "lecture_hall",
        "amphitheater": "amphitheater",
        "classroom": "classroom",
        "lab": "lab",
        "laboratory": "lab",
        "seminar": "seminar",
        "office": "office",
        "meeting": "meeting",
        "study": "study",
    }
    return mapping.get(raw, "classroom")


def _stable_purpose(value: Any) -> str:
    raw = str(value or "other").strip().lower()
    mapping = {
        "course": "course",
        "class": "course",
        "exam": "exam",
        "meeting": "meeting",
        "event": "event",
        "study": "study",
        "other": "other",
    }
    return mapping.get(raw, "other")


def detect_infra(extraction: dict) -> bool:
    for tbl in extraction.get("tables", []):
        hdrs = {normalize_header(h) for h in tbl.get("original_headers", [])}
        if _first_match(hdrs, (
            "roomcode", "roomtype", "capacity", "projector", "smartboard", "maintenance",
            "equipmenttype", "serialnumber", "condition", "room", "worktype", "usage",
        )):
            return True
    return False


def map_infra(extraction: dict) -> list[dict]:
    output: list[dict] = []
    for tbl in extraction.get("tables", []):
        hdrs = {normalize_header(h) for h in tbl.get("original_headers", [])}

        if _first_match(hdrs, ("roomcode", "roomtype", "capacity", "projector", "smartboard", "room")):
            header_map = resolve_header_mapping(
                tbl.get("original_headers", []),
                {
                    "facility": ["facility", "facility_name", "building"],
                    "room_code": ["room_code", "code", "room"],
                    "room_type": ["room_type", "type"],
                    "capacity": ["capacity", "seats"],
                    "floor": ["floor", "level"],
                    "projector": ["has_projector", "projector"],
                    "smartboard": ["has_smartboard", "smartboard"],
                    "ac": ["has_ac", "ac", "aircon"],
                    "accessible": ["is_accessible", "accessible"],
                    "active": ["is_active", "active"],
                },
                domain="infra-room",
            )
            rows = []
            for r in tbl.get("rows", []):
                keys = normalize_row_keys(r)
                code = str(get_by_field(keys, header_map, "room_code", "")).strip()
                if not code:
                    continue
                rows.append({
                    "_target": "dim_room",
                    "_facility_name": str(get_by_field(keys, header_map, "facility", "Main Campus")).strip() or "Main Campus",
                    "room_code": code,
                    "room_type": _stable_room_type(get_by_field(keys, header_map, "room_type", "classroom")),
                    "capacity": to_int(get_by_field(keys, header_map, "capacity", 0)) or 0,
                    "floor": to_int(get_by_field(keys, header_map, "floor", None)),
                    "has_projector": to_bool(get_by_field(keys, header_map, "projector", False)) or False,
                    "has_smartboard": to_bool(get_by_field(keys, header_map, "smartboard", False)) or False,
                    "has_ac": to_bool(get_by_field(keys, header_map, "ac", False)) or False,
                    "is_accessible": to_bool(get_by_field(keys, header_map, "accessible", False)) or False,
                    "is_active": to_bool(get_by_field(keys, header_map, "active", True)) if to_bool(get_by_field(keys, header_map, "active", True)) is not None else True,
                })
            if rows:
                logger.info(f"[Infra Mapper] rooms table → {len(rows)} rows")
                output.extend(rows)

        if _first_match(hdrs, ("usagedate", "slot", "occupied", "actualattendees", "purpose", "usage")):
            header_map = resolve_header_mapping(
                tbl.get("original_headers", []),
                {
                    "room_code": ["room_code", "room"],
                    "date": ["usage_date", "date", "day"],
                    "slot": ["slot", "period"],
                    "occupied": ["is_occupied", "occupied"],
                    "attendees": ["actual_attendees", "attendees", "count"],
                    "purpose": ["purpose", "use"],
                    "booked_by": ["booked_by", "staff", "owner"],
                },
                domain="infra-room-usage",
            )
            rows = []
            for r in tbl.get("rows", []):
                keys = normalize_row_keys(r)
                usage_date = to_date(get_by_field(keys, header_map, "date", ""))
                if not usage_date:
                    continue
                rows.append({
                    "_target": "fact_room_usage",
                    "_room_code": str(get_by_field(keys, header_map, "room_code", "")).strip(),
                    "usage_date": usage_date,
                    "slot": str(get_by_field(keys, header_map, "slot", "AM1")).strip() or "AM1",
                    "is_occupied": to_bool(get_by_field(keys, header_map, "occupied", False)) or False,
                    "actual_attendees": to_int(get_by_field(keys, header_map, "attendees", None)),
                    "purpose": _stable_purpose(get_by_field(keys, header_map, "purpose", "other")),
                    "_booked_by_code": str(get_by_field(keys, header_map, "booked_by", "")).strip() or None,
                })
            if rows:
                logger.info(f"[Infra Mapper] room usage table → {len(rows)} rows")
                output.extend(rows)

        if _first_match(hdrs, ("equipmenttype", "serialnumber", "condition", "available", "maintenance", "device")):
            header_map = resolve_header_mapping(
                tbl.get("original_headers", []),
                {
                    "facility": ["facility", "facility_name", "building"],
                    "equipment_type": ["equipment_type", "type", "device_type"],
                    "brand": ["brand"],
                    "model": ["model"],
                    "serial_number": ["serial_number", "serial"],
                    "purchase_date": ["purchase_date", "bought"],
                    "warranty_end": ["warranty_end", "warranty"],
                    "condition": ["condition", "state"],
                    "available": ["is_available", "available"],
                    "last_maintenance": ["last_maintenance"],
                    "next_maintenance": ["next_maintenance"],
                },
                domain="infra-equipment",
            )
            rows = []
            for r in tbl.get("rows", []):
                keys = normalize_row_keys(r)
                etype = str(get_by_field(keys, header_map, "equipment_type", "other")).strip()
                rows.append({
                    "_target": "fact_it_equipment",
                    "_facility_name": str(get_by_field(keys, header_map, "facility", "Main Campus")).strip() or "Main Campus",
                    "equipment_type": etype,
                    "brand": str(get_by_field(keys, header_map, "brand", "")).strip() or None,
                    "model": str(get_by_field(keys, header_map, "model", "")).strip() or None,
                    "serial_number": str(get_by_field(keys, header_map, "serial_number", "")).strip() or None,
                    "purchase_date": to_date(get_by_field(keys, header_map, "purchase_date", "")),
                    "warranty_end": to_date(get_by_field(keys, header_map, "warranty_end", "")),
                    "condition": map_enum(str(get_by_field(keys, header_map, "condition", "good")).strip(), {
                        "new": "new", "good": "good", "fair": "fair", "needs_repair": "needs_repair",
                        "repair": "needs_repair", "out_of_service": "out_of_service", "broken": "out_of_service",
                    }, default="good"),
                    "is_available": to_bool(get_by_field(keys, header_map, "available", True)) if to_bool(get_by_field(keys, header_map, "available", True)) is not None else True,
                    "last_maintenance": to_date(get_by_field(keys, header_map, "last_maintenance", "")),
                    "next_maintenance": to_date(get_by_field(keys, header_map, "next_maintenance", "")),
                })
            if rows:
                logger.info(f"[Infra Mapper] equipment table → {len(rows)} rows")
                output.extend(rows)

        if _first_match(hdrs, ("worktype", "maintenance", "renovation", "budgetallocated", "status", "contractor")):
            header_map = resolve_header_mapping(
                tbl.get("original_headers", []),
                {
                    "facility": ["facility", "facility_name", "building"],
                    "description": ["description", "work_description"],
                    "work_type": ["work_type", "type"],
                    "start_date": ["start_date", "begin"],
                    "expected_end_date": ["expected_end_date", "expected_end"],
                    "actual_end_date": ["actual_end_date", "end_date"],
                    "status": ["status"],
                    "budget_allocated": ["budget_allocated", "budget"],
                    "budget_spent": ["budget_spent", "spent"],
                    "contractor": ["contractor", "vendor"],
                },
                domain="infra-maintenance",
            )
            rows = []
            for r in tbl.get("rows", []):
                keys = normalize_row_keys(r)
                desc = str(get_by_field(keys, header_map, "description", "")).strip()
                if not desc:
                    continue
                rows.append({
                    "_target": "fact_maintenance_work",
                    "_facility_name": str(get_by_field(keys, header_map, "facility", "Main Campus")).strip() or "Main Campus",
                    "description": desc,
                    "work_type": map_enum(str(get_by_field(keys, header_map, "work_type", "repair")).strip(), {
                        "repair": "repair",
                        "renovation": "renovation",
                        "upgrade": "upgrade",
                        "preventive": "preventive",
                        "emergency": "emergency",
                        "construction": "construction",
                    }, default="repair"),
                    "start_date": to_date(get_by_field(keys, header_map, "start_date", "")) or date.today().isoformat(),
                    "expected_end_date": to_date(get_by_field(keys, header_map, "expected_end_date", "")),
                    "actual_end_date": to_date(get_by_field(keys, header_map, "actual_end_date", "")),
                    "status": map_enum(str(get_by_field(keys, header_map, "status", "planned")).strip(), {
                        "planned": "planned",
                        "in_progress": "in_progress",
                        "progress": "in_progress",
                        "completed": "completed",
                        "delayed": "delayed",
                        "cancelled": "cancelled",
                    }, default="planned"),
                    "budget_allocated": to_float(get_by_field(keys, header_map, "budget_allocated", None)),
                    "budget_spent": to_float(get_by_field(keys, header_map, "budget_spent", None)),
                    "contractor": str(get_by_field(keys, header_map, "contractor", "")).strip() or None,
                })
            if rows:
                logger.info(f"[Infra Mapper] maintenance table → {len(rows)} rows")
                output.extend(rows)

    return output
