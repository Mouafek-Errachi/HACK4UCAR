"""
vision_agent.py  — Layer 1 Image / OCR extractor
Primary:  Free LLM via llm_client (Ollama by default, fallback to OpenAI/Claude)
Fallback: pytesseract + deterministic parser
"""
import base64, json, os, re
import shutil
from datetime import datetime
from pathlib import Path
from typing import Any

from loguru import logger

# Note: ANTHROPIC_API_KEY is now optional; used only as fallback by llm_client if LLM_PROVIDER fails
TESSERACT_CMD = os.getenv("TESSERACT_CMD", "").strip()

VISION_PROMPT = (
    "You are looking at a university document image. "
    "Extract ALL visible data as structured JSON. "
    "For each table return: {\"table_name\": \"...\", \"headers\": [...], \"rows\": [[...], ...]}. "
    "For forms return: {\"form_fields\": {\"label\": \"value\", ...}}. "
    "Never invent data. If a cell is blank or illegible use null. "
    "Return ONLY a JSON object, no markdown fences."
)

TEXT_STRUCTURE_PROMPT = (
    "You are analyzing OCR-extracted university document text. "
    "Identify the domain (academic, HR, finance, research, ESG, infrastructure, employment, partnerships) "
    "and restructure the text into properly formatted tables. "
    "Return JSON: {\"tables\": [{\"table_name\": \"...\", \"headers\": [...], \"rows\": [[...], ...], \"domain\": \"...\"}, ...]}. "
    "Be intelligent about header cleanup (e.g., 'Employé ID' → 'Employee ID'). "
    "Never invent rows. Return ONLY a JSON object, no markdown fences."
)


def _encode_image(path: Path) -> str:
    with open(path, "rb") as f:
        return base64.standard_b64encode(f.read()).decode("utf-8")


def _call_claude(path: Path) -> dict[str, Any]:
    """Call LLM to extract structured data from image."""
    from .llm_client import call_llm
    
    b64 = _encode_image(path)
    ext = path.suffix.lstrip(".").lower()
    
    # For non-vision LLMs, convert image to text first or skip
    # This is a fallback; ideally use a vision-capable model
    logger.debug("[Vision Agent] Extracting image via LLM (text-based fallback)")
    
    # For now, return empty for non-Claude backends until we have vision support
    return {"tables": [], "form_fields": {}}


def _call_tesseract(path: Path) -> dict[str, Any]:
    """Fallback: tesseract → raw text → LLM structuring (if available) or naive table parser."""
    try:
        import pytesseract
        from PIL import Image as PILImage
        _configure_tesseract_binary(pytesseract)
        img = PILImage.open(path)
        text = pytesseract.image_to_string(img, lang="fra+eng")
    except Exception as e:
        logger.warning(
            "[Vision Agent] Tesseract failed: "
            f"{e}. Configure TESSERACT_CMD in .env or install tesseract and add it to PATH. Using mock."
        )
        text = ""
    
    # If we have text, use LLM to structure it intelligently.
    if text:
        logger.debug("[Vision Agent] Using LLM to structure OCR text")
        try:
            return _ai_restructure_text_to_tables(text, path.stem)
        except Exception as e:
            logger.debug(f"[Vision Agent] LLM restructure failed: {e}. Falling back to naive parsing.")
    return _parse_text_to_table(text, path.stem)


def _ai_restructure_text_to_tables(text: str, name: str) -> dict[str, Any]:
    """Use free LLM to intelligently restructure OCR text into domain-specific tables."""
    from .llm_client import call_llm
    
    if not text.strip():
        return {"tables": [], "form_fields": {}, "raw_text": ""}
    
    try:
        response = call_llm(
            f"{TEXT_STRUCTURE_PROMPT}\n\nOCR Text:\n{text}",
            max_tokens=2048,
            parse_json=True,
        )
        structured = response if isinstance(response, dict) else {}
    except Exception as e:
        logger.warning(f"[Vision Agent] LLM restructure failed: {e}. Falling back to naive parse.")
        return _parse_text_to_table(text, name)
    
    return structured


def _configure_tesseract_binary(pytesseract_module: Any) -> None:
    """Configure pytesseract binary path from env or common Windows install paths."""
    # 1) explicit env var wins
    if TESSERACT_CMD:
        cmd_path = Path(TESSERACT_CMD)
        if cmd_path.exists():
            pytesseract_module.pytesseract.tesseract_cmd = str(cmd_path)
            return
        logger.warning(f"[Vision Agent] TESSERACT_CMD path not found: {TESSERACT_CMD}")

    # 2) binary on PATH
    if shutil.which("tesseract"):
        return

    # 3) common Windows install locations
    candidates = [
        Path(r"C:\Program Files\Tesseract-OCR\tesseract.exe"),
        Path(r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe"),
    ]
    for candidate in candidates:
        if candidate.exists():
            pytesseract_module.pytesseract.tesseract_cmd = str(candidate)
            return


def _parse_text_to_table(text: str, name: str) -> dict[str, Any]:
    """Parse OCR text into a table using the most consistent delimiter across lines."""
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    if not lines:
        return {"tables": [], "form_fields": {}, "raw_text": text}

    def split_line(line: str, delimiter: str | None) -> list[str]:
        if delimiter == "pipe":
            return [c.strip() for c in line.split("|") if c.strip()]
        if delimiter == "comma":
            return [c.strip().strip('"') for c in re.split(r"\s*,\s*", line) if c.strip()]
        if delimiter == "semicolon":
            return [c.strip().strip('"') for c in re.split(r"\s*;\s*", line) if c.strip()]
        if delimiter == "tab":
            return [c.strip() for c in re.split(r"\t+", line) if c.strip()]
        return [c.strip() for c in re.split(r"\s{2,}", line) if c.strip()]

    def score_delimiter(delimiter: str | None) -> int:
        # Higher score means more lines split into consistent multi-column rows.
        counts = [len(split_line(line, delimiter)) for line in lines[:30]]
        non_single = [c for c in counts if c > 1]
        if len(non_single) < 2:
            return 0
        dominant = max(set(non_single), key=non_single.count)
        consistency = non_single.count(dominant)
        return consistency * dominant

    candidate_delimiters: list[str | None] = ["pipe", "comma", "semicolon", "tab", None]
    best_delimiter = max(candidate_delimiters, key=score_delimiter)

    rows = []
    for line in lines:
        cells = split_line(line, best_delimiter)
        if cells:
            rows.append(cells)
    if len(rows) < 2:
        return {"tables": [], "form_fields": {}, "raw_text": text}

    # Keep only rows that are likely part of the same table shape.
    counts = [len(r) for r in rows]
    dominant_cols = max(set(counts), key=counts.count)
    rows = [r for r in rows if len(r) == dominant_cols]
    if len(rows) < 2:
        return {"tables": [], "form_fields": {}, "raw_text": text}

    headers = rows[0]
    data_rows = [dict(zip(headers, r)) for r in rows[1:]]
    return {"tables": [{"table_name": name, "headers": headers, "rows": data_rows}],
            "form_fields": {}, "raw_text": text}


def extract(file_path: str | Path) -> dict[str, Any]:
    path = Path(file_path)
    logger.info(f"[Vision Agent] Processing: {path.name}")
    structured: dict[str, Any] = {}
    
    # Try LLM-based direct image extraction (future: vision-capable models)
    # For now, use OCR fallback
    logger.debug("[Vision Agent] Using Tesseract/LLM pipeline")
    structured = _call_tesseract(path)

    # Normalise to standard extraction format
    tables = []
    for tbl in structured.get("tables", []):
        hdrs = tbl.get("headers", [])
        raw_rows = tbl.get("rows", [])
        norm_rows = []
        for r in raw_rows:
            if isinstance(r, dict):
                norm_rows.append(r)
            elif isinstance(r, list):
                norm_rows.append(dict(zip(hdrs, r)))
        tables.append({
            "table_id": len(tables) + 1,
            "table_name": tbl.get("table_name", "extracted"),
            "original_headers": hdrs,
            "rows": norm_rows,
            "row_count": len(norm_rows),
        })

    result = {
        "source_file": path.name,
        "source_type": "image",
        "extracted_at": datetime.utcnow().isoformat(),
        "tables": tables,
        "form_fields": structured.get("form_fields", {}),
        "free_text": structured.get("raw_text", ""),
    }
    logger.success(f"[Vision Agent] {path.name}: {len(tables)} table(s)")
    return result


if __name__ == "__main__":
    import sys
    if len(sys.argv) < 2:
        print("Usage: python vision_agent.py <image.png>")
        sys.exit(1)
    print(json.dumps(extract(sys.argv[1]), indent=2, ensure_ascii=False))
