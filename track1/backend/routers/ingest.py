"""
ingest.py — /api/ingest router
Accepts uploaded files, runs the full 5-layer agent pipeline, returns a report.
"""
import os, shutil, tempfile, traceback
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path
from typing import List, Any

from fastapi import APIRouter, UploadFile, File, HTTPException
from loguru import logger

router = APIRouter()

ALLOWED_EXTS = {".pdf", ".xlsx", ".xls", ".csv", ".png", ".jpg", ".jpeg", ".gif", ".webp"}


def _json_safe(value: Any) -> Any:
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    if isinstance(value, Decimal):
        return float(value)
    return value


def _preview_extraction(extraction: dict, max_rows: int = 5) -> list[dict]:
    previews: list[dict] = []
    for tbl in extraction.get("tables", [])[:5]:
        headers = list(tbl.get("original_headers", []))
        rows = list(tbl.get("rows", []))[:max_rows]
        previews.append({
            "table_name": tbl.get("table_name", "extracted"),
            "headers": headers,
            "rows": rows,
            "row_count": int(tbl.get("row_count", len(tbl.get("rows", [])) or 0)),
        })
    return previews


def _fetch_saved_preview(engine, table_counts: dict[str, int], max_rows: int = 5) -> dict[str, list[dict]]:
    from sqlalchemy import text

    preview: dict[str, list[dict]] = {}
    touched_tables = [t for t, c in (table_counts or {}).items() if int(c or 0) > 0]
    if not touched_tables:
        return preview

    with engine.connect() as conn:
        for table in touched_tables:
            try:
                rs = conn.execute(text(f"SELECT * FROM {table} LIMIT {max_rows}"))
                rows = []
                for row in rs.mappings():
                    rows.append({k: _json_safe(v) for k, v in row.items()})
                preview[table] = rows
            except Exception as exc:
                logger.debug(f"[Ingest] Saved preview skipped for table {table}: {exc}")
    return preview


def _save_uploads(files: List[UploadFile]) -> tuple[Path, list[Path]]:
    """Save uploaded files to a temp directory, return (tmp_dir, file_paths)."""
    tmp_dir = Path(tempfile.mkdtemp(prefix="kpi_ingest_"))
    saved = []
    for f in files:
        ext = Path(f.filename).suffix.lower()
        if ext not in ALLOWED_EXTS:
            logger.warning(f"Skipping unsupported file: {f.filename}")
            continue
        dest = tmp_dir / f.filename
        with open(dest, "wb") as out:
            shutil.copyfileobj(f.file, out)
        saved.append(dest)
        logger.info(f"[Ingest] Saved upload: {dest.name} ({dest.stat().st_size} bytes)")
    return tmp_dir, saved


def _run_pipeline(file_paths: list[Path]) -> dict:
    """Run all pipeline phases on the saved files."""
    import sys
    sys.path.insert(0, str(Path(__file__).parent.parent.parent))  # hackk root

    report = {
        "files": [],
        "phases": {},
        "debug": {"header_mapping": {}},
        "preview": {
            "input": {},
            "saved": {},
        },
        "summary": {
            "files_processed": 0,
            "rows_extracted": 0,
            "rows_valid": 0,
            "rows_rejected": 0,
            "rows_inserted": {},
            "kpi_summaries": {},
            "db_available": False,
        },
    }

    # ── Phase 1: Extract ────────────────────────────────────────────────────
    from agents import pdf_agent, excel_agent, vision_agent
    from agents.mappers import academic_mapper, finance_mapper, hr_mapper, research_mapper
    from agents.mappers.esg_mapper import map_esg
    from agents.mappers.infra_mapper import map_infra
    from agents.mappers.employment_mapper import map_employment
    from agents.mappers.partnership_mapper import map_partnership
    from agents.mappers.base_mapper import begin_mapping_trace, end_mapping_trace, get_mapping_trace

    IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".gif", ".webp"}
    EXCEL_EXTS = {".xlsx", ".xls", ".csv"}

    all_mapped = []
    for path in file_paths:
        ext = path.suffix.lower()
        file_info = {"name": path.name, "type": ext.lstrip("."), "tables": 0, "rows_extracted": 0, "status": "ok"}
        try:
            begin_mapping_trace(path.name)
            if ext == ".pdf":
                extraction = pdf_agent.extract(path)
            elif ext in EXCEL_EXTS:
                extraction = excel_agent.extract(path)
            elif ext in IMAGE_EXTS:
                extraction = vision_agent.extract(path)
            else:
                file_info["status"] = "skipped (unsupported)"
                report["files"].append(file_info)
                continue

            file_info["tables"] = len(extraction.get("tables", []))
            total_rows = sum(t.get("row_count", 0) for t in extraction.get("tables", []))
            file_info["rows_extracted"] = total_rows
            file_info["input_preview"] = _preview_extraction(extraction)
            report["preview"]["input"][path.name] = file_info["input_preview"]

            # Map
            mapped = []
            mapped.extend(academic_mapper.map(extraction))
            mapped.extend(finance_mapper.map(extraction))
            mapped.extend(hr_mapper.map(extraction))
            mapped.extend(research_mapper.map(extraction))
            mapped.extend(map_esg(extraction))
            mapped.extend(map_infra(extraction))
            mapped.extend(map_employment(extraction))
            mapped.extend(map_partnership(extraction))
            file_info["rows_mapped"] = len(mapped)
            file_info["header_mapping_debug"] = get_mapping_trace(path.name)
            report["debug"]["header_mapping"][path.name] = file_info["header_mapping_debug"]
            all_mapped.extend(mapped)

        except Exception as e:
            file_info["status"] = f"error: {str(e)}"
            logger.error(f"[Ingest] Error processing {path.name}: {traceback.format_exc()}")
        finally:
            end_mapping_trace()

        report["files"].append(file_info)

    report["summary"]["files_processed"] = len(file_paths)
    report["summary"]["rows_extracted"]   = sum(f.get("rows_extracted", 0) for f in report["files"])
    report["phases"]["extraction"] = "ok"

    # ── Phase 2: Validate ────────────────────────────────────────────────────
    from agents.validator import validate_all
    valid, rejected, val_report = validate_all(all_mapped)
    report["summary"]["rows_valid"]    = len(valid)
    report["summary"]["rows_rejected"] = len(rejected)
    report["summary"]["pass_rate"]     = val_report.get("pass_rate", 0)
    report["summary"]["rejected_sample"] = [
        {"target": r.get("_target"), "reasons": r.get("_rejection_reasons", [])[:2]}
        for r in rejected[:5]
    ]
    report["phases"]["validation"] = "ok"

    # ── Phase 3: Write to DB ─────────────────────────────────────────────────
    try:
        from agents.db_writer import get_engine, write_rows, compute_kpi_summaries
        engine = get_engine()
        # Quick connectivity test
        with engine.connect():
            pass
        counts = write_rows(valid, engine)
        kpi_results = compute_kpi_summaries(engine)
        saved_preview = _fetch_saved_preview(engine, counts)
        report["summary"]["rows_inserted"]  = counts
        report["preview"]["saved"] = saved_preview
        report["summary"]["kpi_summaries"]  = kpi_results
        report["summary"]["db_available"]   = True
        report["phases"]["db_write"] = "ok"
        report["phases"]["kpi"]      = "ok"
    except Exception as e:
        report["summary"]["db_available"] = False
        report["summary"]["db_error"]     = str(e)
        report["phases"]["db_write"] = f"unavailable: {e}"
        report["phases"]["kpi"]      = "skipped (no DB)"
        logger.warning(f"[Ingest] DB not available: {e}")

    return report


@router.post("/upload")
async def upload_files(files: List[UploadFile] = File(...)):
    """
    Upload PDF / Excel / CSV / image files.
    Runs the full 5-layer agent pipeline and returns an ingestion report.
    """
    if not files:
        raise HTTPException(status_code=400, detail="No files provided")

    tmp_dir, saved_paths = _save_uploads(files)
    try:
        report = _run_pipeline(saved_paths)
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)

    return report


@router.get("/status")
def ingest_status():
    """Check if DB is reachable."""
    try:
        from agents.db_writer import get_engine, row_counts
        engine = get_engine()
        counts = row_counts(engine)
        return {"db_available": True, "table_counts": counts}
    except Exception as e:
        return {"db_available": False, "error": str(e)}


@router.get("/void")
def get_void():
    """Returns list of tables with 0 rows, filtered (no KPI) and simplified names."""
    try:
        from agents.db_writer import get_engine, row_counts
        engine = get_engine()
        counts = row_counts(engine)
        
        void_tables = []
        for r in counts:
            name = r["table"]
            # Exclude KPI tables
            if name.startswith("kpi_"):
                continue
            if r["rows"] == 0:
                # Remove dim_ or fact_ prefix
                simple_name = name.replace("dim_", "").replace("fact_", "")
                void_tables.append(simple_name)
                
        return {"void_count": len(void_tables), "void_tables": void_tables}
    except Exception as e:
        return {"error": str(e)}



