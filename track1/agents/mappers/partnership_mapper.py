"""Partnerships domain mapper."""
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


def detect_partnership(extraction: dict) -> bool:
    for tbl in extraction.get("tables", []):
        hdrs = {normalize_header(h) for h in tbl.get("original_headers", [])}
        if _first_match(hdrs, (
            "agreementtype", "partnername", "studentmobility", "direction", "projecttype", "networkname",
            "institution", "exchange", "mobility", "mou",
        )):
            return True
    return False


def map_partnership(extraction: dict) -> list[dict]:
    output: list[dict] = []
    for tbl in extraction.get("tables", []):
        hdrs = {normalize_header(h) for h in tbl.get("original_headers", [])}

        if _first_match(hdrs, ("agreementtype", "status", "partnername", "domainscovered", "signedby")):
            header_map = resolve_header_mapping(
                tbl.get("original_headers", []),
                {
                    "partner_name": ["partner_name", "institution_name", "institution", "partner"],
                    "country": ["country", "partner_country"],
                    "city": ["city"],
                    "institution_type": ["institution_type", "type"],
                    "world_ranking": ["world_ranking", "ranking"],
                    "website": ["website", "url"],
                    "agreement_type": ["agreement_type", "type"],
                    "start_date": ["start_date", "agreement_start"],
                    "end_date": ["end_date", "agreement_end"],
                    "status": ["status"],
                    "domains": ["domains_covered", "domains"],
                    "signed_by": ["signed_by", "signatory"],
                },
                domain="partnership-agreement",
            )
            rows = []
            for r in tbl.get("rows", []):
                keys = normalize_row_keys(r)
                partner_name = str(get_by_field(keys, header_map, "partner_name", "")).strip()
                if not partner_name:
                    continue
                rows.append({
                    "_target": "fact_agreement",
                    "_partner_name": partner_name,
                    "country": str(get_by_field(keys, header_map, "country", "Tunisia")).strip() or "Tunisia",
                    "city": str(get_by_field(keys, header_map, "city", "")).strip() or None,
                    "institution_type": str(get_by_field(keys, header_map, "institution_type", "other")).strip() or "other",
                    "world_ranking": to_int(get_by_field(keys, header_map, "world_ranking", None)),
                    "website": str(get_by_field(keys, header_map, "website", "")).strip() or None,
                    "agreement_type": map_enum(str(get_by_field(keys, header_map, "agreement_type", "other")).strip(), {
                        "erasmus": "erasmus",
                        "mou": "mou",
                        "cotutelle": "cotutelle",
                        "double degree": "double_degree",
                        "double_degree": "double_degree",
                        "research": "research",
                        "internship": "internship",
                        "staff exchange": "staff_exchange",
                        "other": "other",
                    }, default="other"),
                    "start_date": to_date(get_by_field(keys, header_map, "start_date", "")) or date.today().isoformat(),
                    "end_date": to_date(get_by_field(keys, header_map, "end_date", "")),
                    "status": map_enum(str(get_by_field(keys, header_map, "status", "active")).strip(), {
                        "active": "active",
                        "expired": "expired",
                        "suspended": "suspended",
                        "pending": "pending",
                        "terminated": "terminated",
                    }, default="active"),
                    "domains_covered": str(get_by_field(keys, header_map, "domains", "")).strip() or None,
                    "signed_by": str(get_by_field(keys, header_map, "signed_by", "")).strip() or None,
                })
            if rows:
                logger.info(f"[Partnership Mapper] agreements table → {len(rows)} rows")
                output.extend(rows)

        if _first_match(hdrs, ("studentid", "direction", "durationweeks", "fundingsource", "mobility")):
            header_map = resolve_header_mapping(
                tbl.get("original_headers", []),
                {
                    "student_code": ["student_code", "student_id", "matricule"],
                    "partner_name": ["partner_name", "institution", "partner"],
                    "direction": ["direction"],
                    "program_name": ["program_name", "programme"],
                    "academic_year": ["academic_year", "year"],
                    "start_date": ["start_date"],
                    "end_date": ["end_date"],
                    "duration_weeks": ["duration_weeks", "weeks"],
                    "funding_source": ["funding_source", "source"],
                    "status": ["status"],
                    "agreement_id": ["agreement_id"],
                },
                domain="partnership-mobility",
            )
            rows = []
            for r in tbl.get("rows", []):
                keys = normalize_row_keys(r)
                student_code = str(get_by_field(keys, header_map, "student_code", "")).strip()
                partner_name = str(get_by_field(keys, header_map, "partner_name", "")).strip()
                if not student_code or not partner_name:
                    continue
                rows.append({
                    "_target": "fact_student_mobility",
                    "_student_code": student_code,
                    "_partner_name": partner_name,
                    "direction": map_enum(str(get_by_field(keys, header_map, "direction", "outgoing")).strip(), {
                        "outgoing": "outgoing",
                        "incoming": "incoming",
                    }, default="outgoing"),
                    "program_name": str(get_by_field(keys, header_map, "program_name", "")).strip() or None,
                    "academic_year": normalise_year(get_by_field(keys, header_map, "academic_year", "2024-2025") or "2024-2025"),
                    "start_date": to_date(get_by_field(keys, header_map, "start_date", "")) or date.today().isoformat(),
                    "end_date": to_date(get_by_field(keys, header_map, "end_date", "")),
                    "duration_weeks": to_int(get_by_field(keys, header_map, "duration_weeks", None)),
                    "funding_source": str(get_by_field(keys, header_map, "funding_source", "")).strip() or None,
                    "status": map_enum(str(get_by_field(keys, header_map, "status", "completed")).strip(), {
                        "planned": "planned",
                        "ongoing": "ongoing",
                        "completed": "completed",
                        "cancelled": "cancelled",
                    }, default="completed"),
                    "_agreement_id": str(get_by_field(keys, header_map, "agreement_id", "")).strip() or None,
                })
            if rows:
                logger.info(f"[Partnership Mapper] mobility table → {len(rows)} rows")
                output.extend(rows)

        if _first_match(hdrs, ("projecttype", "fundingbody", "budget", "title", "international")):
            header_map = resolve_header_mapping(
                tbl.get("original_headers", []),
                {
                    "partner_name": ["partner_name", "institution", "partner"],
                    "title": ["title", "project_title"],
                    "project_type": ["project_type", "type"],
                    "funding_body": ["funding_body", "donor"],
                    "start_date": ["start_date"],
                    "end_date": ["end_date"],
                    "status": ["status"],
                    "budget": ["budget", "amount"],
                    "academic_year": ["academic_year", "year"],
                },
                domain="partnership-intl-project",
            )
            rows = []
            for r in tbl.get("rows", []):
                keys = normalize_row_keys(r)
                title = str(get_by_field(keys, header_map, "title", "")).strip()
                if not title:
                    continue
                rows.append({
                    "_target": "fact_intl_project",
                    "_partner_name": str(get_by_field(keys, header_map, "partner_name", "")).strip() or None,
                    "title": title,
                    "project_type": map_enum(str(get_by_field(keys, header_map, "project_type", "other")).strip(), {
                        "erasmus plus": "erasmus_plus",
                        "erasmus_plus": "erasmus_plus",
                        "horizon": "horizon",
                        "bilateral": "bilateral",
                        "tempus": "tempus",
                        "network": "network",
                        "joint degree": "joint_degree",
                        "joint_degree": "joint_degree",
                        "other": "other",
                    }, default="other"),
                    "funding_body": str(get_by_field(keys, header_map, "funding_body", "")).strip() or None,
                    "start_date": to_date(get_by_field(keys, header_map, "start_date", "")) or date.today().isoformat(),
                    "end_date": to_date(get_by_field(keys, header_map, "end_date", "")),
                    "status": map_enum(str(get_by_field(keys, header_map, "status", "active")).strip(), {
                        "active": "active",
                        "completed": "completed",
                        "planned": "planned",
                        "cancelled": "cancelled",
                    }, default="active"),
                    "budget": to_float(get_by_field(keys, header_map, "budget", None)),
                    "academic_year": normalise_year(get_by_field(keys, header_map, "academic_year", "2024-2025") or "2024-2025"),
                })
            if rows:
                logger.info(f"[Partnership Mapper] projects table → {len(rows)} rows")
                output.extend(rows)

        if _first_match(hdrs, ("networkname", "networktype", "membershipstart", "institution")):
            header_map = resolve_header_mapping(
                tbl.get("original_headers", []),
                {
                    "network_name": ["network_name", "name"],
                    "network_type": ["network_type", "type"],
                    "membership_start": ["membership_start", "start_date"],
                    "membership_end": ["membership_end", "end_date"],
                    "is_active": ["is_active", "active"],
                },
                domain="partnership-network",
            )
            rows = []
            for r in tbl.get("rows", []):
                keys = normalize_row_keys(r)
                network_name = str(get_by_field(keys, header_map, "network_name", "")).strip()
                if not network_name:
                    continue
                rows.append({
                    "_target": "fact_academic_network",
                    "network_name": network_name,
                    "network_type": str(get_by_field(keys, header_map, "network_type", "")).strip() or None,
                    "membership_start": to_date(get_by_field(keys, header_map, "membership_start", "")),
                    "membership_end": to_date(get_by_field(keys, header_map, "membership_end", "")),
                    "is_active": to_bool(get_by_field(keys, header_map, "is_active", True)) if to_bool(get_by_field(keys, header_map, "is_active", True)) is not None else True,
                })
            if rows:
                logger.info(f"[Partnership Mapper] network table → {len(rows)} rows")
                output.extend(rows)

    return output
