# -*- coding: utf-8 -*-
"""Tests for app.services.v2.audit_service.AuditService.

Covers:
- log_action: persists an audit record
- list_audit_logs: paginated and filtered queries
- get_user_activity: per-user recent actions
"""
from __future__ import annotations

import pytest
import pytest_asyncio

from app.models.audit import AuditLogRecord


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest_asyncio.fixture
async def audit_service(db_session):
    """Return an AuditService bound to the test session."""
    from app.services.v2.audit_service import AuditService

    return AuditService(db_session)


@pytest_asyncio.fixture
async def sample_logs(audit_service):
    """Create sample audit logs for query tests."""
    log_names = []
    for i in range(5):
        log = await audit_service.log_action(
            username="alice",
            action="login",
            resource_type="session",
            details={"method": "password"},
            ip_address=f"10.0.0.{i}",
            status="success",
        )
        log_names.append(log.id)
    for i in range(3):
        log = await audit_service.log_action(
            username="bob",
            action="create_platform",
            resource_type="platform",
            resource_id=str(i + 1),
            details={"name": f"platform-{i}"},
            status="success",
        )
        log_names.append(log.id)
    return log_names


# ---------------------------------------------------------------------------
# log_action()
# ---------------------------------------------------------------------------


class TestLogAction:
    """Tests for AuditService.log_action()."""

    @pytest.mark.asyncio
    async def test_log_action_persists_record(self, db_session, audit_service):
        """log_action() inserts a record with correct fields."""
        result = await audit_service.log_action(
            username="alice",
            action="login",
            resource_type="session",
            ip_address="10.0.0.1",
            status="success",
        )
        assert result.id is not None
        assert result.username == "alice"
        assert result.action == "login"
        assert result.status == "success"

    @pytest.mark.asyncio
    async def test_log_action_serializes_details(self, db_session, audit_service):
        """log_action() serializes details dict to JSON string."""
        details = {"foo": "bar", "count": 42}
        await audit_service.log_action(
            username="alice",
            action="test_action",
            details=details,
        )

        from sqlalchemy import select

        stmt = select(AuditLogRecord).where(AuditLogRecord.action == "test_action")
        record = (await db_session.execute(stmt)).scalar_one()

        import json

        assert record.details is not None
        assert json.loads(record.details) == details

    @pytest.mark.asyncio
    async def test_log_action_default_status(self, audit_service):
        """Default status is 'success'."""
        result = await audit_service.log_action(username="x", action="y")
        assert result.status == "success"


# ---------------------------------------------------------------------------
# list_audit_logs()
# ---------------------------------------------------------------------------


class TestListAuditLogs:
    """Tests for AuditService.list_audit_logs()."""

    @pytest.mark.asyncio
    async def test_list_audit_logs_empty(self, audit_service):
        """list_audit_logs() returns empty items when no logs exist."""
        result = await audit_service.list_audit_logs()
        assert result["items"] == []
        assert result["total"] == 0

    @pytest.mark.asyncio
    async def test_list_audit_logs_returns_all(self, audit_service, sample_logs):
        """list_audit_logs() returns all logs with correct total."""
        result = await audit_service.list_audit_logs()
        assert result["total"] == 8  # 5 alice + 3 bob
        assert len(result["items"]) == 8

    @pytest.mark.asyncio
    async def test_list_audit_logs_filter_by_username(self, audit_service, sample_logs):
        """list_audit_logs(username=alice) returns only alice's logs."""
        result = await audit_service.list_audit_logs(filters={"username": "alice"})
        assert result["total"] == 5
        assert all(item.username == "alice" for item in result["items"])

    @pytest.mark.asyncio
    async def test_list_audit_logs_filter_by_action(self, audit_service, sample_logs):
        """list_audit_logs(action=login) returns only login logs."""
        result = await audit_service.list_audit_logs(filters={"action": "login"})
        assert result["total"] == 5
        assert all(item.action == "login" for item in result["items"])


# ---------------------------------------------------------------------------
# get_user_activity()
# ---------------------------------------------------------------------------


class TestGetUserActivity:
    """Tests for AuditService.get_user_activity()."""

    @pytest.mark.asyncio
    async def test_get_user_activity_returns_recent(self, audit_service, sample_logs):
        """get_user_activity() returns recent actions for a user."""
        result = await audit_service.get_user_activity("alice")
        assert len(result) == 5
        assert all(item.username == "alice" for item in result)

    @pytest.mark.asyncio
    async def test_get_user_activity_limit(self, audit_service, sample_logs):
        """get_user_activity(limit=2) returns at most 2 entries."""
        result = await audit_service.get_user_activity("alice", limit=2)
        assert len(result) == 2

    @pytest.mark.asyncio
    async def test_get_user_activity_nonexistent(self, audit_service):
        """get_user_activity() returns empty list for unknown user."""
        result = await audit_service.get_user_activity("nobody")
        assert result == []
