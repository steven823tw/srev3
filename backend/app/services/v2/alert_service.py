"""SREv4 Alert management service.

Provides alert lifecycle (acknowledge / resolve), pagination & filtering,
ticket creation linkage, and platform polling orchestration.
"""
from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timezone
from typing import Any

import structlog
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.exceptions import ConflictException, NotFoundException, ValidationException
from app.models.alert import Alert, AlertSeverity, AlertStatus
from app.models.remediation_ticket import RemediationTicket
from app.repositories.alert_repo import AlertRepository

logger = structlog.get_logger(__name__)


class AlertService:
    """V2 告警管理服务.

    Wraps AlertRepository with business logic for filtering, stats,
    acknowledgment, ticket creation, and platform polling.
    """

    def __init__(self, session: AsyncSession) -> None:
        self._session = session
        self._repo = AlertRepository(session)

    # ─── List & Detail ─────────────────────────────────────────────

    async def list_alerts(
        self,
        filters: dict[str, Any] | None = None,
        page: int = 1,
        page_size: int = 50,
    ) -> dict[str, Any]:
        """GET /api/v1/alerts — 告警列表 (分页 / 可筛选).

        Returns ``{items, total, page, pages}``.
        """
        filters = filters or {}
        if page < 1:
            raise ValidationException("page 必须 >= 1")
        if page_size < 1 or page_size > 200:
            raise ValidationException("page_size 必须在 1-200 之间")

        severity = self._parse_severity(filters.get("severity"))
        status_val = self._parse_status(filters.get("status"))
        platform_id = filters.get("platform_id")
        search = filters.get("search")

        offset = (page - 1) * page_size
        items, total = await self._repo.filter_alerts(
            severity=severity,
            status=status_val,
            platform_id=platform_id,
            search=search,
            offset=offset,
            limit=page_size,
        )
        pages = (total + page_size - 1) // page_size if total > 0 else 0
        return {
            "items": items,
            "total": total,
            "page": page,
            "page_size": page_size,
            "pages": pages,
        }

    async def get_alert(self, alert_id: int) -> dict[str, Any] | None:
        """GET /api/v1/alerts/{id} — 告警详情."""
        alert = await self._repo.get_by_id(alert_id)
        if alert is None:
            return None
        return self._alert_to_dict(alert)

    # ─── Lifecycle ─────────────────────────────────────────────────

    async def acknowledge_alert(
        self, alert_id: int, user_id: str, notes: str | None = None
    ) -> dict[str, Any]:
        """PUT /api/v1/alerts/{id}/acknowledge — 确认告警."""
        alert = await self._repo.get_by_id(alert_id)
        if alert is None:
            raise NotFoundException("Alert", str(alert_id))
        if alert.status != AlertStatus.ACTIVE:
            raise ConflictException(
                f"无法确认状态为 '{alert.status.value}' 的告警，仅 'active' 告警可被确认"
            )
        alert.status = AlertStatus.ACKNOWLEDGED
        alert.acknowledged_by = user_id
        alert.acknowledged_at = datetime.now(timezone.utc)
        if notes:
            alert.resolution_notes = (alert.resolution_notes or "") + f"\n[ack] {notes}"
        await self._session.flush()
        await self._session.refresh(alert)
        logger.info("alert_acknowledged_v2", alert_id=alert_id, user=user_id)
        return self._alert_to_dict(alert)

    async def resolve_alert(
        self, alert_id: int, user_id: str, resolution_notes: str
    ) -> dict[str, Any]:
        """PUT /api/v1/alerts/{id}/resolve — 解决告警."""
        if not resolution_notes or not resolution_notes.strip():
            raise ValidationException("resolution_notes 不能为空")
        alert = await self._repo.get_by_id(alert_id)
        if alert is None:
            raise NotFoundException("Alert", str(alert_id))
        if alert.status == AlertStatus.RESOLVED:
            raise ConflictException(f"告警 {alert_id} 已解决")
        alert.status = AlertStatus.RESOLVED
        alert.resolved_by = user_id
        alert.resolved_at = datetime.now(timezone.utc)
        alert.resolution_notes = resolution_notes
        await self._session.flush()
        await self._session.refresh(alert)
        logger.info("alert_resolved_v2", alert_id=alert_id, user=user_id)
        return self._alert_to_dict(alert)

    # ─── Ticket Creation ───────────────────────────────────────────

    async def create_ticket_from_alert(self, alert_id: int) -> dict[str, Any]:
        """POST /api/v1/alerts/{id}/create-ticket — 从告警创建工单."""
        alert = await self._repo.get_by_id(alert_id)
        if alert is None:
            raise NotFoundException("Alert", str(alert_id))

        ticket_id = f"TKT-{alert_id}-{int(datetime.now(timezone.utc).timestamp())}"
        ticket = RemediationTicket(
            id=ticket_id,
            incident_id=alert_id,
            risk_level=alert.severity.value if alert.severity else "P3",
            remediation_type="alert_driven",
            title=f"[告警] {alert.title}",
            description=alert.description,
            platform=alert.source,
            status="open",
        )
        self._session.add(ticket)
        await self._session.flush()
        await self._session.refresh(ticket)
        logger.info("ticket_created_from_alert", alert_id=alert_id, ticket_id=ticket_id)
        return {
            "id": ticket.id,
            "title": ticket.title,
            "status": ticket.status,
            "created_at": ticket.created_at.isoformat() if ticket.created_at else None,
        }

    # ─── Stats ─────────────────────────────────────────────────────

    async def get_alert_stats(self) -> dict[str, Any]:
        """GET /api/v1/alerts/stats — 告警统计.

        Returns
        -------
        dict
            {
              total: int,
              by_severity: {critical: N, warning: N, info: N},
              by_status: {active: N, acknowledged: N, resolved: N}
            }
        """
        total = await self._repo.count_active()

        # Group by severity
        severity_counts = await self._repo.count_by_severity()
        by_severity: dict[str, int] = {"critical": 0, "warning": 0, "info": 0}
        for row in severity_counts:
            sev_val = row["severity"].value if hasattr(row["severity"], "value") else row["severity"]
            count = row["count"]
            if sev_val in (AlertSeverity.P0, AlertSeverity.P0.value):
                by_severity["critical"] += count
            elif sev_val in (AlertSeverity.P1, AlertSeverity.P1.value):
                by_severity["critical"] += count
            elif sev_val in (AlertSeverity.P2, AlertSeverity.P2.value):
                by_severity["warning"] += count
            else:
                by_severity["info"] += count

        # Group by status
        by_status = await self._count_by_status()

        return {
            "total": total,
            "by_severity": by_severity,
            "by_status": by_status,
        }

    # ─── Platform Polling ──────────────────────────────────────────

    async def poll_platform_alerts(self, session: AsyncSession, platform_id: int) -> list[dict[str, Any]]:
        """轮询平台告警 (从适配器收集).

        Queries alerts whose source matches the platform. In a full adapter
        implementation this would call the adapter's ``collect_alerts()``
        method; here we filter by source for backward compatibility.
        """
        stmt = (
            select(Alert)
            .where(Alert.source == str(platform_id))
            .order_by(Alert.created_at.desc())
        )
        result = await session.execute(stmt)
        alerts = result.scalars().all()
        return [self._alert_to_dict(a) for a in alerts]

    # ─── Internal helpers ──────────────────────────────────────────

    async def _count_by_status(self) -> dict[str, int]:
        """Count alerts grouped by status."""
        stmt = (
            select(Alert.status, func.count())
            .group_by(Alert.status)
        )
        result = await self._session.execute(stmt)
        counts: dict[str, int] = {"active": 0, "acknowledged": 0, "resolved": 0, "suppressed": 0}
        for row in result.all():
            key = row[0].value if hasattr(row[0], "value") else row[0]
            if key in counts:
                counts[key] = row[1]
        return counts

    @staticmethod
    def _parse_severity(value: str | None) -> AlertSeverity | None:
        """Parse a severity string into an AlertSeverity enum member."""
        if value is None:
            return None
        try:
            return AlertSeverity(value.upper())
        except ValueError:
            return None

    @staticmethod
    def _parse_status(value: str | None) -> AlertStatus | None:
        """Parse a status string into an AlertStatus enum member."""
        if value is None:
            return None
        try:
            return AlertStatus(value.lower())
        except ValueError:
            return None

    @staticmethod
    def _alert_to_dict(alert: Alert) -> dict[str, Any]:
        """Serialize an Alert ORM instance to a JSON-friendly dict."""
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
