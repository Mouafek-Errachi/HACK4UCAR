"""
research_mapper.py — Layer 3
Maps extracted tables → dim_researcher, fact_publication, fact_research_project
"""
from loguru import logger
from .base_mapper import (
    to_float, to_int, to_bool, to_date, map_enum,
    normalize_header, normalize_row_keys, resolve_header_mapping, get_by_field,
)

PUB_TYPE_MAP = {
    "journal_article": "journal_article", "article": "journal_article",
    "conference_paper": "conference_paper", "conférence": "conference_paper",
    "book_chapter": "book_chapter", "chapitre": "book_chapter",
    "book": "book", "livre": "book",
    "thesis": "thesis", "thèse": "thesis",
    "report": "report", "rapport": "report",
    "patent_pub": "patent_pub", "brevet": "patent_pub",
    "other": "other",
}
PROJECT_STATUS_MAP = {
    "actif": "active", "active": "active",
    "terminé": "completed", "completed": "completed",
    "proposé": "proposed", "proposed": "proposed",
    "annulé": "cancelled", "cancelled": "cancelled",
    "suspendu": "suspended", "suspended": "suspended",
}
FUNDING_TYPE_MAP = {
    "national": "national", "européen": "european", "european": "european",
    "bilatéral": "bilateral", "bilateral": "bilateral",
    "privé": "private", "private": "private",
    "interne": "internal", "internal": "internal",
    "other": "other",
}


def detect(extraction: dict) -> bool:
    keywords = {"publication", "doi", "revue", "projet", "financement", "indexe", "citations", "title"}
    for tbl in extraction.get("tables", []):
        hdrs = {normalize_header(h) for h in tbl.get("original_headers", [])}
        if hdrs & keywords:
            return True
    return False


def map_publications(table: dict) -> list[dict]:
    header_map = resolve_header_mapping(
        table.get("original_headers", []),
        {
            "staff_code": ["code staff", "matricule", "staff_code"],
            "title": ["titre", "title"],
            "pub_type": ["type", "pub_type", "publication_type"],
            "year": ["annee", "year", "publication_year"],
            "international": ["international", "is_international"],
            "venue": ["revue conference", "venue", "journal_or_venue"],
            "doi": ["doi"],
            "indexed_in": ["indexe", "indexed_in"],
            "citations": ["citations", "citation_count"],
        },
        domain="research-publications",
    )

    rows = []
    for r in table.get("rows", []):
        keys = normalize_row_keys(r)
        staff_code = str(get_by_field(keys, header_map, "staff_code", "")).strip()
        title = str(get_by_field(keys, header_map, "title", "")).strip()
        if not title:
            continue
        raw_type = str(get_by_field(keys, header_map, "pub_type", "other")).strip()
        pub_type = map_enum(raw_type, PUB_TYPE_MAP, default="other")
        year = to_int(get_by_field(keys, header_map, "year", 2024)) or 2024
        intl = to_bool(get_by_field(keys, header_map, "international", "Non"))
        rows.append({
            "_target": "fact_publication",
            "_staff_code": staff_code,
            "title": title,
            "pub_type": pub_type,
            "publication_year": year,
            "journal_or_venue": str(get_by_field(keys, header_map, "venue", "")).strip() or None,
            "doi": str(get_by_field(keys, header_map, "doi", "")).strip() or None,
            "indexed_in": str(get_by_field(keys, header_map, "indexed_in", "")).strip() or None,
            "is_international": intl if intl is not None else False,
            "citation_count": to_int(get_by_field(keys, header_map, "citations", 0)) or 0,
        })
    return rows


def map_projects(table: dict) -> list[dict]:
    header_map = resolve_header_mapping(
        table.get("original_headers", []),
        {
            "title": ["titre", "title"],
            "status": ["statut", "status"],
            "funding_type": ["type", "funding_type"],
            "international": ["international", "is_international"],
            "lead_staff_code": ["lead staff", "matricule", "lead_staff_code"],
            "start_date": ["date debut", "start_date"],
            "end_date": ["date fin", "end_date"],
            "funding_amount": ["financement tnd", "funding", "funding_amount"],
            "funding_source": ["source", "funding_source"],
        },
        domain="research-projects",
    )

    rows = []
    for r in table.get("rows", []):
        keys = normalize_row_keys(r)
        title = str(get_by_field(keys, header_map, "title", "")).strip()
        if not title:
            continue
        raw_status = str(get_by_field(keys, header_map, "status", "active")).strip()
        status  = map_enum(raw_status, PROJECT_STATUS_MAP, default="active")
        raw_ft = str(get_by_field(keys, header_map, "funding_type", "other")).strip()
        ftype   = map_enum(raw_ft, FUNDING_TYPE_MAP, default="other")
        intl = to_bool(get_by_field(keys, header_map, "international", "Non"))
        rows.append({
            "_target": "fact_research_project",
            "_lead_staff_code": str(get_by_field(keys, header_map, "lead_staff_code", "")).strip(),
            "title": title,
            "status": status,
            "start_date": to_date(get_by_field(keys, header_map, "start_date", "")) or "2022-01-01",
            "end_date": to_date(get_by_field(keys, header_map, "end_date", "")) or None,
            "funding_amount": to_float(get_by_field(keys, header_map, "funding_amount", 0)) or 0.0,
            "funding_source": str(get_by_field(keys, header_map, "funding_source", "")).strip() or None,
            "funding_type": ftype,
            "is_international": intl if intl is not None else False,
        })
    return rows


def map(extraction: dict) -> list[dict]:
    output = []
    for tbl in extraction.get("tables", []):
        hdrs_lower = [normalize_header(h) for h in tbl.get("original_headers", [])]
        if any(k in hdrs_lower for k in (
            "doi", "revueconference", "citations", "title", "publicationtype", "publicationyear", "citationcount"
        )):
            mapped = map_publications(tbl)
            logger.info(f"[Research Mapper] publications → {len(mapped)} rows")
            output.extend(mapped)
        elif any(k in hdrs_lower for k in (
            "financementtnd", "financement", "funding", "fundingamount", "fundingtype", "startdate"
        )):
            mapped = map_projects(tbl)
            logger.info(f"[Research Mapper] projects → {len(mapped)} rows")
            output.extend(mapped)
    return output
