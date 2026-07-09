# -*- coding: utf-8 -*-
"""End-to-end tests for the V2 Audit API via HTTP client.

Tests all audit endpoints:
- GET /audit/logs: list logs with filters and pagination
- GET /audit/users/{username}/activity: user activity timeline
"""
from __future__ import annotations

import pytest


@pytest.fixture
def auth_headers():
    """Return headers with a valid JWT token for the dev-user fallback."""
    from app.core.security import create_access_token

    token = create_access_token(subject="test-user")
    return {"Authorization": f"Bearer {token}"}


async def _create_test_logs(client, auth_headers):
    """Create some audit log entries by exercising RBAC endpoints."""
    # Create users to generate indirect audit logs
    for i in range(3):
        await client.post(
            "/rbac/users",
            json={"username": f"audit_user_{i}", "password": "Pass1!"},
            headers=auth_headers,
        )


class TestListAuditLogsEndpoint:
    """GET /api/v1/audit/logs — list audit logs."""

    @pytest.mark.asyncio
    async def test_list_audit_logs_returns_200(self, client, auth_headers):
        """GET /audit/logs returns 200 with items and total."""
        resp = await client.get("/api/v1/audit/logs", headers=auth_headers)
        assert resp.status_code == 200
        data = resp.json()
        assert "items" in data
        assert "total" in data

    @pytest.mark.asyncio
    async def test_list_audit_logs_pagination(self, client, auth_headers):
        """GET /audit/logs?page=1&page_size=2 returns paginated results."""
        resp = await client.get("/api/v1/audit/logs?page=1&page_size=2", headers=auth_headers)
        assert resp.status_code == 200
        data = resp.json()
        assert data["page"] == 1
        assert data["page_size"] == 2
        assert len(data["items"]) <= 2


class TestUserActivityEndpoint:
    """GET /api/v1/audit/users/{username}/activity — user activity timeline."""

    @pytest.mark.asyncio
    async def test_get_user_activity_nonexistent(self, client, auth_headers):
        """GET /audit/users/{username}/activity returns empty for unknown user."""
        resp = await client.get("/api/v1/audit/users/nobody/activity", headers=auth_headers)
        assert resp.status_code == 200
        data = resp.json()
        assert data["username"] == "nobody"
        assert data["items"] == []

    @pytest.mark.asyncio
    async def test_get_user_activity_returns_logs(self, client, auth_headers):
        """After creating users, admin user activity can be queried."""
        # Create a user so that some state changes happen
        await client.post(
            "/api/v1/rbac/users",
            json={"username": "activity_user", "password": "Pass1!"},
            headers=auth_headers,
        )
        # Get admin activity (admin is the test default user)
        resp = await client.get("/api/v1/audit/users/test-user/activity", headers=auth_headers)
        assert resp.status_code == 200
        assert resp.json()["username"] == "test-user"
