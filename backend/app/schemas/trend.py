"""Pydantic schemas for Trend and Prediction API."""
from __future__ import annotations

from pydantic import BaseModel


class TrendMetricPoint(BaseModel):
    """A single data point in a trend series."""
    timestamp: str
    value: float


class TrendMetric(BaseModel):
    """A single metric with history and forecast."""
    metric_id: str
    name: str
    unit: str
    history: list[TrendMetricPoint] = []
    forecast: list[TrendMetricPoint] = []
    threshold: float | None = None
    forecast_exhaustion_date: str | None = None
    confidence: float = 0.0


class TrendMetricsResponse(BaseModel):
    """All trend metrics response."""
    metrics: list[TrendMetric] = []
    generated_at: str = ""