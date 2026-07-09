"""SREv4 Alert API router.

Provides paginated listing, detail view, acknowledgment, resolution,
ticket creation, and stats aggregation for alerts.
"""
from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Body, Depends, Query, Request
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies import CurrentUser, get_current_user, get_db
from app.models.alert import Alert, AlertSeverity, AlertStatus
from app.schemas.alert import AlertResponse

router = APIRouter(prefix="/alerts", tags=["Alerts V2"])


def _alert_to_dict(alert: Alert) -> dict[str, Any]:
    """Serialize an Alert ORM instance."""
    return {
        "id": alert.id,
        "title": alert.title,
        "description": alert.description,
        "severity": alert.severity.value if alert.severity else None,
        "status": alert.status.value if alert.status else None,
        "source": alert.source,
        "asset_id": alert.asset_id,
        "metric_name": alert.metric_name,
        "metric_value": alert.metric_value,
        "threshold": alert.threshold,
        "acknowledged_by": alert.acknowledged_by,
        "acknowledged_at": alert.acknowledged_at.isoformat() if alert.acknowledged_at else None,
        "resolved_by": alert.resolved_by,
        "resolved_at": alert.resolved_at.isoformat() if alert.resolved_at else None,
        "resolution_notes": alert.resolution_notes,
        "created_at": alert.created_at.isoformat() if alert.created_at else None,
        "updated_at": alert.updated_at.isoformat() if alert.updated_at else None,
    }


def _serialize_alert(alert: Alert) -> AlertResponse:
    """Serialize Alert into AlertResponse schema (backward-compat route)."""
    return AlertResponse.model_validate(alert)


class AlertAcknowledgeBody(BaseModel):
    notes: str | None = None


class AlertResolveBody(BaseModel):
    resolution_notes: str = ""


async def _get_alert_service(session: AsyncSession = Depends(get_db)):
    """Inject AlertServiceV2 from the session."""
    from app.services.v2.alert_service import AlertService

    return AlertService(session)


# ─── Endpoints ────────────────────────────────────────────────────

@router.get("")
async def list_alerts(
    severity: str | None = Query(None, description="按严重程度筛选"),
    platform_id: int | None = Query(None, description="按平台 ID 筛选"),
    status: str | None = Query(None, description="按状态筛选"),
    search: str | None = Query(None, description="搜索标题/描述"),
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(50, ge=1, le=200, description="每页条数"),
    limit: int | None = Query(None, description="每页条数 (兼容旧版，优先级高于 page_size)"),
    service=Depends(_get_alert_service),
) -> dict[str, Any]:
    """告警列表 — 分页 & 可筛选."""
    # limit is a backwards-compat alias; takes precedence if provided
    effective_page_size = limit if limit is not None else page_size
    filters: dict[str, Any] = {}
    if severity:
        filters["severity"] = severity
    if platform_id is not None:
        filters["platform_id"] = platform_id
    if status:
        filters["status"] = status
    if search:
        filters["search"] = search

    result = await service.list_alerts(filters=filters, page=page, page_size=effective_page_size)
    result["items"] = [_alert_to_dict(a) for a in result["items"]]
    return result


@router.get("/stats")
async def get_alert_stats(
    service=Depends(_get_alert_service),
) -> dict[str, Any]:
    """告警统计."""
    return await service.get_alert_stats()


@router.get("/{alert_id}")
async def get_alert(
    alert_id: int,
    service=Depends(_get_alert_service),
) -> dict[str, Any]:
    """告警详情."""
    alert = await service.get_alert(alert_id)
    if alert is None:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail=f"告警 {alert_id} 不存在")
    return alert


@router.put("/{alert_id}/acknowledge")
async def acknowledge_alert(
    alert_id: int,
    service=Depends(_get_alert_service),
    _current_user: str = Depends(get_current_user),
) -> dict[str, Any]:
    """确认告警."""
    notes = None
    return await service.acknowledge_alert(alert_id, _current_user, notes)


@router.put("/{alert_id}/resolve")
async def resolve_alert(
    alert_id: int,
    request: Request,
    service=Depends(_get_alert_service),
    _current_user: str = Depends(get_current_user),
) -> dict[str, Any]:
    """解决告警."""
    import json
    resolution_notes = ""
    body = await request.body()
    if body:
        data = json.loads(body)
        resolution_notes = data.get("resolution_notes", "")
    return await service.resolve_alert(alert_id, _current_user, resolution_notes)


@router.post("/{alert_id}/create-ticket")
async def create_ticket(
    alert_id: int,
    service=Depends(_get_alert_service),
) -> dict[str, Any]:
    """从告警创建工单."""
    return await service.create_ticket_from_alert(alert_id)
