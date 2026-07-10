"""Threshold analyzer — numeric value comparison against warn/crit thresholds."""
from __future__ import annotations

from typing import Any

import structlog

from app.analyzers.base import AnalysisResult, BaseAnalyzer

logger = structlog.get_logger(__name__)


class ThresholdAnalyzer(BaseAnalyzer):
    """Compare a numeric value against warning and critical thresholds.

    Config:
        warn: Warning threshold value.
        crit: Critical threshold value.
        direction: 'above' (value > threshold = bad) or 'below' (value < threshold = bad).
        unit: Optional unit label for display.
    """

    def analyse(self, raw_value: Any, config: dict) -> AnalysisResult:
        warn = config.get("warn")
        crit = config.get("crit")
        direction = config.get("direction", "above")
        unit = config.get("unit", "")

        # Parse numeric value
        parsed = self._parse_number(raw_value)
        if parsed is None:
            return AnalysisResult(
                status="error",
                reason=f"Cannot parse '{raw_value}' as a number",
            )

        # Evaluate based on direction
        if direction == "above":
            if crit is not None and parsed > crit:
                return AnalysisResult(
                    status="critical",
                    reason=f"{parsed}{unit} exceeds critical threshold {crit}{unit}",
                    parsed_value=parsed,
                    threshold_warn=warn,
                    threshold_crit=crit,
                )
            if warn is not None and parsed > warn:
                return AnalysisResult(
                    status="warning",
                    reason=f"{parsed}{unit} exceeds warning threshold {warn}{unit}",
                    parsed_value=parsed,
                    threshold_warn=warn,
                    threshold_crit=crit,
                )
        elif direction == "below":
            if crit is not None and parsed < crit:
                return AnalysisResult(
                    status="critical",
                    reason=f"{parsed}{unit} below critical threshold {crit}{unit}",
                    parsed_value=parsed,
                    threshold_warn=warn,
                    threshold_crit=crit,
                )
            if warn is not None and parsed < warn:
                return AnalysisResult(
                    status="warning",
                    reason=f"{parsed}{unit} below warning threshold {warn}{unit}",
                    parsed_value=parsed,
                    threshold_warn=warn,
                    threshold_crit=crit,
                )

        return AnalysisResult(
            status="pass",
            reason=f"{parsed}{unit} within normal range",
            parsed_value=parsed,
            threshold_warn=warn,
            threshold_crit=crit,
        )

    @staticmethod
    def _parse_number(value: Any) -> float | None:
        """Parse a value to float, returning None on failure.

        Handles dicts by extracting the most relevant numeric field.
        """
        if value is None:
            return None

        # If dict, extract the most relevant metric
        if isinstance(value, dict):
            # Priority order for extraction
            for key in ("usage_pct", "value", "cpu_usage_pct", "mem_usage_pct", "count"):
                if key in value:
                    try:
                        return float(value[key])
                    except (ValueError, TypeError):
                        continue
            # Try first numeric value in dict
            for v in value.values():
                try:
                    return float(v)
                except (ValueError, TypeError):
                    continue
            return None

        try:
            return float(str(value).strip())
        except (ValueError, TypeError):
            return None
