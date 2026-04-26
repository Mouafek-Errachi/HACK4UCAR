"""base_mapper.py — shared utilities for all domain mappers."""
import json
import os
import re
import unicodedata
from datetime import date, datetime
from typing import Any

from loguru import logger


_MAPPING_TRACE_CONTEXT: str | None = None
_MAPPING_TRACE: dict[str, list[dict[str, Any]]] = {}


# ── Type helpers ──────────────────────────────────────────────────────────────
def to_bool(v: Any) -> bool | None:
    if v is None or str(v).strip() == "":
        return None
    return str(v).strip().lower() in ("oui", "yes", "1", "true", "vrai", "✓")

def to_float(v: Any) -> float | None:
    if v is None or str(v).strip() == "":
        return None
    s = str(v).strip().replace(" ", "").replace("\xa0", "")
    # If we have both , and .
    if "," in s and "." in s:
        if s.rfind(",") > s.rfind("."):
            s = s.replace(".", "").replace(",", ".")
        else:
            s = s.replace(",", "")
    elif "," in s:
        if s.count(",") > 1:
            s = s.replace(",", "")
        else:
            s = s.replace(",", ".")
    try:
        return float(s)
    except ValueError:
        return None

def to_int(v: Any) -> int | None:
    f = to_float(v)
    return int(f) if f is not None else None

def to_date(v: Any) -> str | None:
    if v is None or str(v).strip() == "":
        return None
    s = str(v).strip()
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%Y/%m/%d"):
        try:
            return datetime.strptime(s, fmt).strftime("%Y-%m-%d")
        except ValueError:
            continue
    return None

def normalise_year(v: Any) -> str | None:
    """'2024/25' or '2024-25' → '2024-2025'"""
    if v is None:
        return None
    s = str(v).strip()
    m = re.match(r"(\d{4})[/\-](\d{2,4})", s)
    if m:
        y1, y2 = m.group(1), m.group(2)
        if len(y2) == 2:
            y2 = y1[:2] + y2
        return f"{y1}-{y2}"
    if re.match(r"\d{4}", s):
        y = int(s[:4])
        return f"{y}-{y+1}"
    return s

def map_enum(value: Any, mapping: dict, default: str | None = None) -> str | None:
    if value is None:
        return default
    v = str(value).strip().lower()
    for src, tgt in mapping.items():
        if src.lower() == v:
            return tgt
    return default or v[:30]


# ── Header mapping helpers (deterministic + optional AI fallback) ────────────
def normalize_header(value: Any) -> str:
    s = unicodedata.normalize("NFKD", str(value or "")).encode("ascii", "ignore").decode("ascii")
    return re.sub(r"[^a-z0-9]+", "", s.lower())


def normalize_row_keys(row: dict[str, Any]) -> dict[str, Any]:
    return {normalize_header(k): v for k, v in row.items()}


def begin_mapping_trace(file_name: str) -> None:
    global _MAPPING_TRACE_CONTEXT
    _MAPPING_TRACE_CONTEXT = file_name
    _MAPPING_TRACE[file_name] = []


def end_mapping_trace() -> None:
    global _MAPPING_TRACE_CONTEXT
    _MAPPING_TRACE_CONTEXT = None


def get_mapping_trace(file_name: str) -> list[dict[str, Any]]:
    return list(_MAPPING_TRACE.get(file_name, []))


def _first_non_empty(keys: dict[str, Any], aliases: list[str]) -> Any:
    for alias in aliases:
        value = keys.get(alias)
        if value is not None and str(value).strip() != "":
            return value
    for key, value in keys.items():
        if value is None or str(value).strip() == "":
            continue
        if any(alias in key for alias in aliases):
            return value
    return None


def _ai_suggest_header_mapping(
    original_headers: list[str],
    pending_aliases: dict[str, list[str]],
    domain: str,
) -> dict[str, str]:
    from ..llm_client import call_llm
    
    if not pending_aliases or not original_headers:
        return {}

    prompt = {
        "task": "Map each target field to the best matching source header.",
        "domain": domain,
        "source_headers": original_headers,
        "target_fields": pending_aliases,
        "rules": [
            "Return JSON only.",
            "Use only headers from source_headers.",
            "If no confident match, use null.",
        ],
        "output_format": {"target_field": "source_header_or_null"},
    }

    try:
        response = call_llm(
            json.dumps(prompt, ensure_ascii=False),
            max_tokens=800,
            parse_json=True,
        )
        data = response if isinstance(response, dict) else {}
        if not isinstance(data, dict):
            return {}

        valid_headers = set(original_headers)
        mapped: dict[str, str] = {}
        for field, header in data.items():
            if isinstance(field, str) and isinstance(header, str) and header in valid_headers:
                mapped[field] = header
        return mapped
    except Exception as exc:
        logger.debug(f"[Mapper] AI header mapping skipped: {exc}")
        return {}


def resolve_header_mapping(
    original_headers: list[str],
    field_aliases: dict[str, list[str]],
    domain: str,
) -> dict[str, str]:
    """
    Resolve each canonical field to a normalized header key.
    Uses deterministic matching first, then optional AI fallback.
    """
    norm_headers = {normalize_header(h): h for h in original_headers}
    resolved: dict[str, str] = {}
    pending: dict[str, list[str]] = {}
    deterministic_resolved: dict[str, str] = {}
    ai_resolved: dict[str, str] = {}

    for field, aliases in field_aliases.items():
        norm_aliases = [normalize_header(a) for a in aliases]
        matched = _first_non_empty(norm_headers, norm_aliases)
        if matched:
            resolved[field] = normalize_header(matched)
            deterministic_resolved[field] = str(matched)
        else:
            pending[field] = aliases

    if pending:
        ai_map = _ai_suggest_header_mapping(original_headers, pending, domain)
        for field, header in ai_map.items():
            if field in pending:
                resolved[field] = normalize_header(header)
                ai_resolved[field] = header

    if _MAPPING_TRACE_CONTEXT is not None:
        unresolved = sorted([f for f in field_aliases.keys() if f not in resolved])
        _MAPPING_TRACE.setdefault(_MAPPING_TRACE_CONTEXT, []).append({
            "domain": domain,
            "source_headers": list(original_headers),
            "deterministic": [{"field": f, "header": h} for f, h in sorted(deterministic_resolved.items())],
            "ai": [{"field": f, "header": h} for f, h in sorted(ai_resolved.items())],
            "unresolved": unresolved,
        })

    return resolved


def get_by_field(
    normalized_row: dict[str, Any],
    header_map: dict[str, str],
    field: str,
    default: Any = "",
) -> Any:
    key = header_map.get(field)
    if key is None:
        return default
    value = normalized_row.get(key, default)
    if value is None:
        return default
    return value

# ── Common enum maps ──────────────────────────────────────────────────────────
ROLE_MAP = {
    "enseignant": "teaching", "teaching": "teaching",
    "professor": "teaching", "lecturer": "teaching", "teacher": "teaching",
    "administratif": "administrative", "administrative": "administrative",
    "admin": "administrative", "administration": "administrative",
    "recherche": "research", "research": "research",
    "technique": "technical", "technical": "technical",
    "direction": "management", "management": "management",
}
CONTRACT_MAP = {
    "permanent": "permanent", "titulaire": "permanent",
    "cdd": "fixed_term", "fixed_term": "fixed_term",
    "fixed": "fixed_term", "fixed term": "fixed_term",
    "temps partiel": "part_time", "part_time": "part_time",
    "vacataire": "visiting", "visiting": "visiting",
    "externe": "external", "external": "external",
}
STATUS_ENROLLMENT_MAP = {
    "inscrit": "enrolled", "enrolled": "enrolled",
    "admis": "completed_year", "completed_year": "completed_year",
    "abandonné": "dropped_out", "dropped_out": "dropped_out",
    "diplômé": "graduated", "graduated": "graduated",
    "congé": "on_leave", "on_leave": "on_leave",
    "transféré": "transferred", "transferred": "transferred",
}
ATTENDANCE_MAP = {
    "présent": "present", "present": "present", "✓": "present",
    "absent": "absent", "✗": "absent",
    "justifié": "justified", "justified": "justified",
    "retard": "late", "late": "late",
}
DEGREE_MAP = {
    "licence": "Licence", "lf": "Licence", "master": "Master",
    "doctorat": "Doctorat", "ingénieur": "Ingénieur",
    "bts": "BTS", "dut": "DUT",
}
TRAINING_TYPE_MAP = {
    "pédagogique": "pedagogical", "pedagogical": "pedagogical",
    "technique": "technical", "technical": "technical",
    "management": "management",
    "recherche": "research", "research": "research",
    "digital": "digital", "numérique": "digital",
    "langue": "language", "language": "language",
}
