"""Enum analyzer — check if a value matches expected values."""
from __future__ import annotations

from typing import Any

import structlog

from app.analyzers.base import AnalysisResult, BaseAnalyzer

logger = structlog.get_logger(__name__)


class EnumAnalyzer(BaseAnalyzer):
    """Check if a collected value is in the set of expected values.

    Config:
        expected_values: List of acceptable string values.
        match_field: Optional field name for display (default: 'result').
    """

    def analyse(self, raw_value: Any, config: dict) -> AnalysisResult:
        expected = config.get("expected_values", [])
        field = config.get("match_field", "result")

        # Extract value from dict if needed
        if isinstance(raw_value, dict):
            # Look for 'status' or 'value' field
            value_str = str(raw_value.get("status", raw_value.get("value", ""))).strip()
        else:
            value_str = str(raw_value).strip() if raw_value is not None else ""

        if value_str in expected:
            return AnalysisResult(
                status="pass",
                reason=f"{field}='{value_str}' matches expected values",
                parsed_value=None,
            )

        return AnalysisResult(
            status="critical",
            reason=f"{field}='{value_str}' not in expected values {expected}",
            parsed_value=None,
        )
