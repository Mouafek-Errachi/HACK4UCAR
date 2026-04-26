"""
orchestrator.py — Layer 2
Routes files to extraction agents → domain mappers.
"""
from pathlib import Path
from typing import Any
from loguru import logger

from . import pdf_agent, excel_agent, vision_agent
from .mappers import academic_mapper, finance_mapper, hr_mapper, research_mapper
from .mappers.esg_mapper import map_esg
from .mappers.infra_mapper import map_infra
from .mappers.employment_mapper import map_employment
from .mappers.partnership_mapper import map_partnership

IMAGE_EXTS  = {".png", ".jpg", ".jpeg", ".gif", ".webp"}
EXCEL_EXTS  = {".xlsx", ".xls", ".csv"}


def _route_agent(path: Path) -> dict[str, Any]:
    ext = path.suffix.lower()
    if ext == ".pdf":
        return pdf_agent.extract(path)
    elif ext in EXCEL_EXTS:
        return excel_agent.extract(path)
    elif ext in IMAGE_EXTS:
        return vision_agent.extract(path)
    else:
        logger.warning(f"[Orchestrator] Unknown file type: {path.name} — skipped")
        return {}


def _route_mapper(extraction: dict) -> list[dict]:
    """Apply ALL mappers and merge results (a file can span multiple domains)."""
    results = []
    results.extend(academic_mapper.map(extraction))
    results.extend(finance_mapper.map(extraction))
    results.extend(hr_mapper.map(extraction))
    results.extend(research_mapper.map(extraction))
    results.extend(map_esg(extraction))
    results.extend(map_infra(extraction))
    results.extend(map_employment(extraction))
    results.extend(map_partnership(extraction))
    return results


def run(data_sources_dir: str | Path) -> tuple[list[dict], dict]:
    """
    Main entry. Returns (all_mapped_rows, inventory_report).
    """
    root = Path(data_sources_dir)
    files = sorted(
        p for p in root.rglob("*")
        if p.is_file() and p.suffix.lower() in {".pdf",".xlsx",".xls",".csv"} | IMAGE_EXTS
    )
    logger.info(f"[Orchestrator] Found {len(files)} file(s) under {root}")

    inventory = []
    all_rows: list[dict] = []

    for f in files:
        ext = f.suffix.lower()
        domain_guess = _guess_domain(f.stem)
        method = ("pdfplumber" if ext==".pdf"
                  else "pandas/openpyxl" if ext in EXCEL_EXTS
                  else "Claude/Tesseract")
        inventory.append({
            "file": f.name, "type": ext.lstrip("."),
            "domain": domain_guess, "method": method,
        })
        extraction = _route_agent(f)
        if not extraction:
            continue
        mapped = _route_mapper(extraction)
        logger.info(f"[Orchestrator] {f.name} → {len(mapped)} mapped rows")
        all_rows.extend(mapped)

    report = {
        "files_found": len(files),
        "total_mapped_rows": len(all_rows),
        "inventory": inventory,
    }
    return all_rows, report


def _guess_domain(stem: str) -> str:
    stem_lower = stem.lower()
    if any(k in stem_lower for k in ("grade","note","enrollment","inscript","attend")):
        return "Academic"
    if any(k in stem_lower for k in ("staff","personnel","hr","training","formation")):
        return "HR"
    if any(k in stem_lower for k in ("budget","finance","expense","depense")):
        return "Finance"
    if any(k in stem_lower for k in ("research","publication","project","patent")):
        return "Research"
    return "Unknown"
