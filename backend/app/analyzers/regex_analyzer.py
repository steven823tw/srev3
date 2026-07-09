"""Regex analyzer — check if a value matches a regex pattern."""
from __future__ import annotations

import re
from typing import Any

import structlog

from app.analyzers.base import AnalysisResult, BaseAnalyzer

logger = structlog.get_logger(__name__)


class RegexAnalyzer(BaseAnalyzer):
    """Check if a collected value matches a regex pattern.

    Config:
        pattern: Regular expression pattern.
        fail_if_no_match: If True, non-matching = critical. If False, matching = critical.
    """

    def analyse(self, raw_value: Any, config: dict) -> AnalysisResult:
        pattern = config.get("pattern", "")
        fail_if_no_match = config.get("fail_if_no_match", True)

        value_str = str(raw_value).strip() if raw_value is not None else ""

        try:
            matched = bool(re.search(pattern, value_str))
        except re.error as e:
            return AnalysisResult(
                status="error",
                reason=f"Invalid regex pattern '{pattern}': {e}",
            )

        if fail_if_no_match:
            if matched:
                return AnalysisResult(
                    status="pass",
                    reason=f"'{value_str}' matches pattern '{pattern}'",
                )
            return AnalysisResult(
                status="critical",
                reason=f"'{value_str}' does not match pattern '{pattern}'",
            )
        else:
            if matched:
                return AnalysisResult(
                    status="critical",
                    reason=f"'{value_str}' matches excluded pattern '{pattern}'",
                )
            return AnalysisResult(
                status="pass",
                reason=f"'{value_str}' does not match excluded pattern '{pattern}'",
            )
