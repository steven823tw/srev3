"""Base analyzer — abstract interface for check result analysis."""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any


@dataclass
class AnalysisResult:
    """Result of analysing a collected value against thresholds.

    Attributes:
        status: One of 'pass', 'warning', 'critical', 'error'.
        reason: Human-readable explanation.
        parsed_value: The numeric value extracted from raw data.
        threshold_warn: The warning threshold that was applied.
        threshold_crit: The critical threshold that was applied.
    """
    status: str
    reason: str | None = None
    parsed_value: float | None = None
    threshold_warn: float | None = None
    threshold_crit: float | None = None


class BaseAnalyzer(ABC):
    """Abstract base class for all analyzers."""

    @abstractmethod
    def analyse(self, raw_value: Any, config: dict) -> AnalysisResult:
        """Analyse a raw collected value against configuration.

        Args:
            raw_value: The raw value from the collector.
            config: Analyzer-specific configuration (thresholds, expected values, etc.).

        Returns:
            AnalysisResult with status and details.
        """
        ...
