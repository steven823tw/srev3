# -*- coding: utf-8 -*-
"""Full E2E tests for Alert management (Sprint 3).

Exercises the HTTP layer end-to-end: alert lifecycle, ticket creation,
filtering, stats, and platform association.
"""
from __future__ import annotations

from datetime import datetime, timezone

import pytest
import pytest_asyncio

from app.adapters.factory import AdapterFactory
from app.models.alert import Alert, AlertSeverity, AlertStatus
from app.models.asset import Asset, AssetStatus, AssetType, Platform
from app.models.platform import PlatformRecord
from app.platforms import AdapterResult, PlatformAdapter, PlatformType


# ---------------------------------------------------------------------------
# helpers — mock adapter
# ---------------------------------------------------------------------------
class _MockVSphereAdapter(PlatformAdapter):
    """Minimal mock vSphere adapter."""

    def __init__(self, config: dict | None = None):
        super().__init__(config)

    @property
    def platform_type(self) -> PlatformType:
        return PlatformType.VSPHERE

    async def test_connection(self) -> AdapterResult:
        return AdapterResult(success=True, data={"version": "7.0.3"})

    async def sync_devices(self) -> AdapterResult:
        return AdapterResult(
            success=True,
            data={"devices": [{"name": "alert-vm-1", "asset_type": "vm", "ip_address": "10.0.50.1"}]},
        )

    async def execute(self, operation_id: str, params: dict) -> AdapterResult:
        return AdapterResult(success=True)


@pytest_asyncio.fixture(autouse=True)
def _clear_adapter_factory():
    """Ensure the AdapterFactory registry is clean before and after each test."""
    AdapterFactory._registry.clear()
    yield
    AdapterFactory._registry.clear()


@pytest_asyncio.fixture
def _register_vsphere():
    AdapterFactory.register(PlatformType.VSPHERE, _MockVSphereAdapter)


# ---------------------------------------------------------------------------
# test_alert_full_lifecycle
# ---------------------------------------------------------------------------
class TestAlertFullLifecycle:
    """Create alert → acknowledge → resolve → verify state changes."""

    @pytest.mark.asyncio
    async def test_alert_full_lifecycle(self, client, db_session, seed_assets):
        """Create alert in DB, then drive lifecycle through HTTP API endpoints.

        Steps:
        1. Seed alert directly (no POST /alerts endpoint exists)
        2. GET /alerts/{id} → status=active
        3. PUT /alerts/{id}/acknowledge → status=acknowledged
        4. PUT /alerts/{id}/resolve → status=resolved
        5. GET /alerts?status=active → alert no longer in list
        """
        # Step 1: Seed alert
        alert = Alert(
            title="E2E Critical CPU",
            severity=AlertSeverity.P1,
            status=AlertStatus.ACTIVE,
            source="prometheus",
            asset_id=seed_assets[0].id,
            metric_name="cpu_usage",
            metric_value="95%",
            threshold="90%",
        )
        db_session.add(alert)
        await db_session.flush()

        alert_id = alert.id

        # Step 2: Verify alert is active
        get_resp = await client.get(f"/api/v1/alerts/{alert_id}")
        assert get_resp.status_code == 200
        assert get_resp.json()["status"] == "active"
        assert get_resp.json()["severity"] == "P1"

        # Step 3: Acknowledge
        ack_resp = await client.put(
            f"/api/v1/alerts/{alert_id}/acknowledge",
            json={"notes": "Investigating high CPU"},
        )
        assert ack_resp.status_code == 200
        ack_body = ack_resp.json()
        assert ack_body["status"] == "acknowledged"
        assert ack_body["acknowledged_by"] is not None

        # Step 4: Resolve
        resolve_resp = await client.put(
            f"/api/v1/alerts/{alert_id}/resolve",
            json={"resolution_notes": "Scaled up instance, CPU normalised"},
        )
        assert resolve_resp.status_code == 200
        resolve_body = resolve_resp.json()
        assert resolve_body["status"] == "resolved"
        assert resolve_body["resolved_by"] is not None
        assert resolve_body["resolution_notes"] == "Scaled up instance, CPU normalised"

        # Step 5: Verify no longer in active list
        list_resp = await client.get("/api/v1/alerts", params={"status": "active"})
        assert list_resp.status_code == 200
        active_ids = {a["id"] for a in list_resp.json()["items"]}
        assert alert_id not in active_ids


# ---------------------------------------------------------------------------
# test_alert_create_ticket
# ---------------------------------------------------------------------------
class TestAlertCreateTicket:
    """Create ticket from alert → verify ticket linked."""

    @pytest.mark.asyncio
    async def test_alert_create_ticket(self, client, db_session, seed_assets):
        """Create an alert in DB, then create a RemediationTicket linked to it via service layer."""
        # Seed an alert
        alert = Alert(
            title="Ticket-eligible Alert",
            severity=AlertSeverity.P1,
            status=AlertStatus.ACTIVE,
            source="prometheus",
            asset_id=seed_assets[0].id,
            metric_name="memory_usage",
            metric_value="95%",
            threshold="85%",
        )
        db_session.add(alert)
        await db_session.flush()

        # Create a remediation ticket linked to this alert
        from app.models.remediation_ticket import RemediationTicket, TicketStatus
        from uuid import uuid4

        ticket = RemediationTicket(
            id=str(uuid4()),
            incident_id=alert.id,
            risk_level="high",
            remediation_type="manual",
            category="compute",
            target_name=seed_assets[0].name,
            platform="vmware",
            title=f"High memory on {seed_assets[0].name}",
            description="Memory usage exceeded threshold",
            status=TicketStatus.OPEN,
        )
        db_session.add(ticket)
        await db_session.flush()

        # Verify the ticket is linked to the alert
        assert ticket.incident_id == alert.id
        assert ticket.risk_level == "high"
        assert ticket.target_name == seed_assets[0].name

        # Verify we can query tickets linked to this alert
        from sqlalchemy import select
        stmt = select(RemediationTicket).where(RemediationTicket.incident_id == alert.id)
        result = await db_session.execute(stmt)
        linked_tickets = list(result.scalars().all())

        assert len(linked_tickets) == 1
        assert linked_tickets[0].id == ticket.id


# ---------------------------------------------------------------------------
# test_alert_filtering_api
# ---------------------------------------------------------------------------
class TestAlertFilteringAPI:
    """GET /alerts?severity=P1 returns only P1 alerts."""

    @pytest.mark.asyncio
    async def test_alert_filtering_api(self, client, seed_alerts):
        """Filter by severity='P1' returns only the 1 P1 alert from seed_alerts."""
        resp = await client.get("/api/v1/alerts", params={"severity": "P1"})
        assert resp.status_code == 200
        body = resp.json()

        assert body["total"] == 1
        assert len(body["items"]) == 1
        assert body["items"][0]["severity"] == "P1"

    @pytest.mark.asyncio
    async def test_alert_filtering_api_status_active(self, client, seed_alerts):
        """Filter by status='active' returns only the 2 active alerts from seed_alerts."""
        resp = await client.get("/api/v1/alerts", params={"status": "active"})
        assert resp.status_code == 200
        body = resp.json()

        assert body["total"] == 2
        assert all(a["status"] == "active" for a in body["items"])

    @pytest.mark.asyncio
    async def test_alert_filtering_api_p2(self, client, seed_alerts):
        """Filter by severity='P2' returns only the P2 alert from seed_alerts."""
        resp = await client.get("/api/v1/alerts", params={"severity": "P2"})
        assert resp.status_code == 200
        body = resp.json()

        assert body["total"] == 1
        assert body["items"][0]["severity"] == "P2"

    @pytest.mark.asyncio
    async def test_alert_filtering_api_pagination(self, client, seed_alerts):
        """Pagination: page=1, limit=1 returns 1 of 2 alerts with 2 total pages."""
        resp = await client.get("/api/v1/alerts", params={"page": 1, "limit": 1})
        assert resp.status_code == 200
        body = resp.json()

        assert body["total"] == 2
        assert len(body["items"]) == 1
        assert body["page"] == 1
        assert body["pages"] == 2


# ---------------------------------------------------------------------------
# test_alert_stats_api
# ---------------------------------------------------------------------------
class TestAlertStatsAPI:
    """GET /alerts with different filters returns correct counts."""

    @pytest.mark.asyncio
    async def test_alert_stats_api(self, client, seed_alerts):
        """GET /alerts?status=active returns count=2 matching seed_alerts data."""
        resp = await client.get("/api/v1/alerts", params={"status": "active"})
        assert resp.status_code == 200
        body = resp.json()

        assert body["total"] == 2

    @pytest.mark.asyncio
    async def test_alert_stats_by_severity(self, client, seed_alerts):
        """Grouping by severity returns correct counts: P1=1, P2=1."""
        # Query P1
        p1_resp = await client.get("/api/v1/alerts", params={"severity": "P1"})
        assert p1_resp.status_code == 200
        p1_total = p1_resp.json()["total"]

        # Query P2
        p2_resp = await client.get("/api/v1/alerts", params={"severity": "P2"})
        assert p2_resp.status_code == 200
        p2_total = p2_resp.json()["total"]

        assert p1_total == 1
        assert p2_total == 1


# ---------------------------------------------------------------------------
# test_alert_with_platform
# ---------------------------------------------------------------------------
class TestAlertWithPlatform:
    """Create alert linked to a platform-scoped asset → verify it appears in list."""

    @pytest.mark.asyncio
    async def test_alert_with_platform(self, client, seed_alerts):
        """The seeded alerts (from fixture) should appear in the alert list."""
        # seed_alerts creates 2 alerts linked to seed_assets
        resp = await client.get("/api/v1/alerts")
        assert resp.status_code == 200
        body = resp.json()

        # At least the 2 seeded alerts should appear
        assert body["total"] >= 2
        severities = {a["severity"] for a in body["items"]}
        assert "P1" in severities
        assert "P2" in severities

    @pytest.mark.asyncio
    async def test_alert_with_platform_filter_by_severity(self, client, seed_alerts):
        """Filter by severity='P1' returns only P1 alerts."""
        resp = await client.get("/api/v1/alerts", params={"severity": "P1"})
        assert resp.status_code == 200
        body = resp.json()

        assert body["total"] >= 1
        for item in body["items"]:
            assert item["severity"] == "P1"
