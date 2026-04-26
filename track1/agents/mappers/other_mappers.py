"""Compatibility shim for legacy imports."""

from .esg_mapper import detect_esg, map_esg
from .infra_mapper import detect_infra, map_infra
from .employment_mapper import detect_employment, map_employment
from .partnership_mapper import detect_partnership, map_partnership

__all__ = [
    "detect_esg",
    "map_esg",
    "detect_infra",
    "map_infra",
    "detect_employment",
    "map_employment",
    "detect_partnership",
    "map_partnership",
]
