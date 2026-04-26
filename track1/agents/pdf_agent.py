"""
pdf_agent.py  — Layer 1 PDF extractor
Uses pdfplumber to extract tables and text from PDF files.
"""
import json
from datetime import datetime
from pathlib import Path
from typing import Any

import pdfplumber
from loguru import logger


def extract(file_path: str | Path) -> dict[str, Any]:
    path = Path(file_path)
    logger.info(f"[PDF Agent] Processing: {path.name}")
    result: dict[str, Any] = {
        "source_file": path.name,
        "source_type": "pdf",
        "extracted_at": datetime.utcnow().isoformat(),
        "tables": [],
        "free_text": "",
    }
    raw_text_pages = []
    with pdfplumber.open(path) as pdf:
        for page_num, page in enumerate(pdf.pages, 1):
            # ── Extract tables ────────────────────────────────────────────────
            page_tables = page.extract_tables()
            for tbl_idx, raw in enumerate(page_tables):
                if not raw or len(raw) < 2:
                    continue
                headers = [str(h).strip() if h else f"col_{i}"
                           for i, h in enumerate(raw[0])]
                rows = []
                for row in raw[1:]:
                    if any(cell for cell in row):          # skip blank rows
                        record = {}
                        for h, cell in zip(headers, row):
                            record[h] = cell.strip() if isinstance(cell, str) else cell
                        rows.append(record)
                result["tables"].append({
                    "table_id": len(result["tables"]) + 1,
                    "page": page_num,
                    "table_index_on_page": tbl_idx,
                    "original_headers": headers,
                    "rows": rows,
                    "row_count": len(rows),
                })
            # ── Extract free text (pages with no tables) ──────────────────────
            if not page_tables:
                txt = page.extract_text() or ""
                if txt.strip():
                    raw_text_pages.append(f"[Page {page_num}]\n{txt.strip()}")

    result["free_text"] = "\n\n".join(raw_text_pages)
    total_rows = sum(t["row_count"] for t in result["tables"])
    logger.success(
        f"[PDF Agent] {path.name}: {len(result['tables'])} table(s), "
        f"{total_rows} rows, {len(raw_text_pages)} text-only page(s)"
    )
    return result


if __name__ == "__main__":
    import sys
    if len(sys.argv) < 2:
        print("Usage: python pdf_agent.py <file.pdf>")
        sys.exit(1)
    out = extract(sys.argv[1])
    print(json.dumps(out, indent=2, ensure_ascii=False))
