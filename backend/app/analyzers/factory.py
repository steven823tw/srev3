"""Analyzer factory — returns the appropriate analyzer for a given type."""
from __future__ import annotations

from app.analyzers.base import BaseAnalyzer
from app.analyzers.enum_analyzer import EnumAnalyzer
from app.analyzers.regex_analyzer import RegexAnalyzer
from app.analyzers.threshold_analyzer import ThresholdAnalyzer

_ANALYZER_MAP: dict[str, type[BaseAnalyzer]] = {
    "threshold": ThresholdAnalyzer,
    "enum": EnumAnalyzer,
    "regex": RegexAnalyzer,
}


def get_analyzer(analyzer_type: str) -> BaseAnalyzer:
    """Get an analyzer instance by type name.

    Args:
        analyzer_type: One of 'threshold', 'enum', 'regex'.

    Returns:
        An instance of the requested analyzer.

    Raises:
        ValueError: If analyzer_type is not recognized.
    """
    cls = _ANALYZER_MAP.get(analyzer_type)
    if cls is None:
        raise ValueError(
            f"Unknown analyzer type: '{analyzer_type}'. "
            f"Available: {list(_ANALYZER_MAP.keys())}"
        )
    return cls()
