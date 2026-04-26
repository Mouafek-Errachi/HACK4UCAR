"""
finance_mapper.py — Layer 3
Maps extracted tables → dim_budget_category, fact_budget, fact_expenditure
"""
from loguru import logger
from .base_mapper import (
    to_float, map_enum,
    normalize_header, normalize_row_keys, resolve_header_mapping, get_by_field,
)

BUDGET_TYPE_MAP = {
    "personnel": "personnel", "salaires": "personnel",
    "capital": "capital", "équipements": "capital",
    "fonctionnement": "operational", "operational": "operational",
    "recherche": "research", "research": "research",
    "infrastructure": "infrastructure", "infrastructures": "infrastructure",
}


def detect(extraction: dict) -> bool:
    keywords = {"alloue", "consomme", "budget", "taux", "fiscale", "depense", "montant", "allocated", "consumed"}
    for tbl in extraction.get("tables", []):
        hdrs = {normalize_header(h) for h in tbl.get("original_headers", [])}
        if hdrs & keywords:
            return True
    return False


def map_budget(table: dict) -> list[dict]:
    header_map = resolve_header_mapping(
        table.get("original_headers", []),
        {
            "dept": ["departement", "department", "dept_name"],
            "category": ["categorie", "category", "category_name"],
            "type": ["type", "category_type"],
            "allocated": ["alloue tnd", "alloue", "allocated", "allocated_amount"],
            "consumed": ["consomme tnd", "consomme", "consumed", "consumed_amount"],
            "fiscal_year": ["fiscal_year", "annee fiscale", "year"],
        },
        domain="finance-budget",
    )

    rows = []
    for r in table.get("rows", []):
        keys = normalize_row_keys(r)
        dept = str(get_by_field(keys, header_map, "dept", "")).strip()
        cat = str(get_by_field(keys, header_map, "category", "")).strip()
        raw_type = str(get_by_field(keys, header_map, "type", "other")).strip()
        btype = map_enum(raw_type, BUDGET_TYPE_MAP, default="other")
        alloc = to_float(get_by_field(keys, header_map, "allocated", ""))
        consumed = to_float(get_by_field(keys, header_map, "consumed", ""))
        fiscal_year = int(to_float(get_by_field(keys, header_map, "fiscal_year", 2024)) or 2024)
        if alloc is None:
            continue
        rows.append({
            "_target": "fact_budget",
            "_dept_name": dept,
            "_category_name": cat,
            "_category_type": btype,
            "fiscal_year": fiscal_year,
            "allocated_amount": alloc,
            "consumed_amount": consumed or 0.0,
            "approved_by": None,
            "approved_date": None,
        })
    return rows


def map(extraction: dict) -> list[dict]:
    output = []
    for tbl in extraction.get("tables", []):
        hdrs_lower = [normalize_header(h) for h in tbl.get("original_headers", [])]
        if any(k in hdrs_lower for k in (
            "allouetnd", "consommetnd", "alloue", "budget", "allocated", "consumed",
            "allocatedamount", "consumedamount", "fiscalyear", "categoryname"
        )):
            mapped = map_budget(tbl)
            logger.info(f"[Finance Mapper] budget table → {len(mapped)} rows")
            output.extend(mapped)
    return output
