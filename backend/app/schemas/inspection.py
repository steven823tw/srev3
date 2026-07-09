"""Pydantic schemas for Inspection API."""
from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict


class InspectionRunRequest(BaseModel):
    """Request to trigger a manual inspection."""
    platform: str | None = None
    check_unit_ids: list[str] | None = None


class InspectionRunResponse(BaseModel):
    """Response for an inspection run."""
    model_config = ConfigDict(from_attributes=True)

    id: str
    trigger: str
    platform: str | None
    status: str
    total_checks: int
    passed: int
    warnings: int
    criticals: int
    errors: int
    tickets_created: int
    health_score: float | None
    started_at: datetime | None
    finished_at: datetime | None
    created_at: datetime


class CheckResultResponse(BaseModel):
    """Response for a single check result."""
    model_config = ConfigDict(from_attributes=True)

    id: str
    run_id: str
    check_unit_id: str
    target_type: str | None
    target_id: str | None
    target_name: str | None
    raw_value: dict | None
    parsed_value: float | None
    status: str
    reason: str | None
    threshold_warn: float | None
    threshold_crit: float | None
    skipped: bool
    skip_reason: str | None
    ticket_id: str | None
    duration_ms: int | None
    created_at: datetime


class InspectionRunDetailResponse(InspectionRunResponse):
    """Inspection run with results included."""
    results: list[CheckResultResponse] = []


class CheckUnitResponse(BaseModel):
    """Response for a check unit definition."""
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    category: str
    platform: str
    target_type: str
    collector_type: str
    analyzer_type: str
    risk_level: str
    remediation_type: str | None
    default_interval_min: int
    priority: int
    timeout_sec: int
    enabled: bool
    tags: list | None
    description: str | None


class HealthScoreResponse(BaseModel):
    """Aggregated health score."""
    total_score: float
    grade: str
    platforms: dict[str, dict[str, Any]]
    total_checks: int
    passed: int
    warnings: int
    criticals: int
    errors: int
    last_run_at: datetime | None



class HealthBreakdownItem(BaseModel):
    """Per-platform health breakdown."""
    platform: str
    score: float = 0.0
    level: str = "N/A"
    check_count: int = 0
    passed: int = 0
    warning: int = 0
    critical: int = 0
    error: int = 0


class HealthBreakdownResponse(BaseModel):
    """Aggregated health breakdown response."""
    overall_score: float = 0.0
    overall_level: str = "N/A"
    items: list[HealthBreakdownItem] = []
    generated_at: str = ""