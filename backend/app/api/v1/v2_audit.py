# -*- coding: utf-8 -*-
"""V2 Audit API endpoints — SREv4 audit log querying.

Provides read-only access to the audit log for security review.
Uses ``Depends(get_current_user)`` (not ``Depends(CurrentUser)``) due to a
FastAPI bug with Annotated type aliases.
"""
from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.dependencies import get_current_user
from app.services.v2.audit_service import AuditService

router = APIRouter(prefix="/audit", tags=["Audit V2"])


# ---------------------------------------------------------------------------
# Service dependency
# ---------------------------------------------------------------------------


def get_audit_service(session: AsyncSession = Depends(get_db)) -> AuditService:
    """Return an AuditService bound to the current DB session."""
    return AuditService(session)


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------


@router.get("/logs", summary="List audit logs")
async def list_audit_logs(
    username: str | None = None,
    action: str | None = None,
    status: str | None = None,
    resource_type: str | None = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    user: str = Depends(get_current_user),
    service: AuditService = Depends(get_audit_service),
) -> dict[str, Any]:
    """List audit logs with filters and pagination.

    Filters:
    - username: exact match on username
    - action: exact match on action
    - status: success or failure
    - resource_type: platform / asset / user / etc.
    - page / page_size: pagination
    """
    filters = {}
    if username:
        filters["username"] = username
    if action:
        filters["action"] = action
    if status:
        filters["status"] = status
    if resource_type:
        filters["resource_type"] = resource_type

    result = await service.list_audit_logs(filters=filters, page=page, page_size=page_size)
    return {
        "items": [vars(i) for i in result["items"]],
        "total": result["total"],
        "page": result["page"],
        "page_size": result["page_size"],
    }


@router.get("/users/{username}/activity", summary="Get user activity")
async def get_user_activity(
    username: str,
    limit: int = Query(50, ge=1, le=200),
    user: str = Depends(get_current_user),
    service: AuditService = Depends(get_audit_service),
) -> dict[str, Any]:
    """Get recent activity (audit trail) for a specific user."""
    items = await service.get_user_activity(username, limit=limit)
    return {
        "username": username,
        "items": [vars(i) for i in items],
        "total": len(items),
    }
