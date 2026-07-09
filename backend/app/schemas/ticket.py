"""Pydantic schemas for Ticket API."""
from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict


class TicketResponse(BaseModel):
    """Response for a single ticket."""
    model_config = ConfigDict(from_attributes=True)

    id: str
    title: str
    risk_level: str
    remediation_type: str
    status: str
    category: str | None
    target_type: str | None
    target_id: str | None
    target_name: str | None
    platform: str | None
    description: str | None
    recommended_action: str | None
    assigned_to: str | None
    approved_by: str | None
    playbook_id: str | None
    retry_count: int
    verify_passed: bool | None
    created_at: datetime
    updated_at: datetime


class TicketListResponse(BaseModel):
    """Paginated list of tickets."""
    items: list[TicketResponse]
    total: int

class TicketCreateRequest(BaseModel):
    """Request to create a new ticket manually."""
    title: str
    description: str | None = None
    risk_level: str = "medium"
    platform: str | None = None

