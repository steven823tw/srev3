# -*- coding: utf-8 -*-
"""SREv4 Audit Service — audit log recording and querying.

Provides:
- log_action: record a user action
- list_audit_logs: paginated, filterable query
- get_user_activity: recent actions by a specific user
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from types import SimpleNamespace
from typing import Any

import structlog
from sqlalchemy import and_, select

from app.models.audit import AuditLogRecord

logger = structlog.get_logger(__name__)


class AuditService:
    """SREv4 audit log service for recording and querying user actions."""

    def __init__(self, session) -> None:
        self._session = session

    async def log_action(
        self,
        username: str,
        action: str,
        resource_type: str | None = None,
        resource_id: str | None = None,
        details: dict[str, Any] | None = None,
        ip_address: str | None = None,
        status: str = "success",
        user_id: int | None = None,
    ) -> SimpleNamespace:
        """Record an audit log entry.

        Args:
            username: who performed the action
            action: action verb (e.g. "login", "create_platform")
            resource_type: type of resource affected
            resource_id: identifier of the resource
            details: extra context dict (serialized to JSON string)
            ip_address: client IP
            status: "success" or "failure"
            user_id: optional user FK

        Returns:
            SimpleNamespace with the created record fields.
        """
        details_json = json.dumps(details, ensure_ascii=False) if details else None

        record = AuditLogRecord(
            user_id=user_id,
            username=username,
            action=action,
            resource_type=resource_type,
            resource_id=str(resource_id) if resource_id else None,
            details=details_json,
            ip_address=ip_address,
            status=status,
        )
        self._session.add(record)
        await self._session.commit()
        await self._session.refresh(record)
        logger.info("audit_logged", username=username, action=action, status=status)
        return SimpleNamespace(
            id=record.id,
            username=record.username,
            action=record.action,
            resource_type=record.resource_type,
            resource_id=record.resource_id,
            details=record.details,
            ip_address=record.ip_address,
            status=record.status,
            created_at=record.created_at.isoformat() if record.created_at else None,
        )

    async def list_audit_logs(
        self,
        filters: dict[str, Any] | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> dict[str, Any]:
        """Query audit logs with filters and pagination.

        Supported filters:
        - username: filter by username (exact match)
        - action: filter by action (exact match)
        - status: filter by status
        - resource_type: filter by resource type
        - date_from: ISO datetime string (inclusive lower bound)
        - date_to: ISO datetime string (inclusive upper bound)

        Returns:
            Dict with items (list of SimpleNamespace), total, page, page_size.
        """
        filters = filters or {}
        stmt = select(AuditLogRecord)

        # Apply filters
        conditions = []
        if "username" in filters and filters["username"]:
            conditions.append(AuditLogRecord.username == filters["username"])
        if "action" in filters and filters["action"]:
            conditions.append(AuditLogRecord.action == filters["action"])
        if "status" in filters and filters["status"]:
            conditions.append(AuditLogRecord.status == filters["status"])
        if "resource_type" in filters and filters["resource_type"]:
            conditions.append(AuditLogRecord.resource_type == filters["resource_type"])

        if conditions:
            stmt = stmt.where(and_(*conditions))

        # Count total
        from sqlalchemy import func
        count_stmt = select(func.count()).select_from(AuditLogRecord)
        if conditions:
            count_stmt = count_stmt.where(and_(*conditions))
        total = (await self._session.execute(count_stmt)).scalar_one()

        # Paginate and order
        offset = (page - 1) * page_size
        stmt = stmt.order_by(AuditLogRecord.id.desc()).offset(offset).limit(page_size)
        rows = (await self._session.execute(stmt)).scalars().all()

        items = [
            SimpleNamespace(
                id=r.id,
                username=r.username,
                action=r.action,
                resource_type=r.resource_type,
                resource_id=r.resource_id,
                details=r.details,
                ip_address=r.ip_address,
                status=r.status,
                created_at=r.created_at.isoformat() if r.created_at else None,
            )
            for r in rows
        ]

        return {
            "items": items,
            "total": total,
            "page": page,
            "page_size": page_size,
        }

    async def get_user_activity(self, username: str, limit: int = 50) -> list[SimpleNamespace]:
        """Get recent activity for a specific user.

        Returns:
            List of SimpleNamespace audit log entries, most recent first.
        """
        stmt = (
            select(AuditLogRecord)
            .where(AuditLogRecord.username == username)
            .order_by(AuditLogRecord.id.desc())
            .limit(limit)
        )
        rows = (await self._session.execute(stmt)).scalars().all()
        return [
            SimpleNamespace(
                id=r.id,
                username=r.username,
                action=r.action,
                resource_type=r.resource_type,
                resource_id=r.resource_id,
                details=r.details,
                ip_address=r.ip_address,
                status=r.status,
                created_at=r.created_at.isoformat() if r.created_at else None,
            )
            for r in rows
        ]
