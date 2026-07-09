# -*- coding: utf-8 -*-
"""Tests for app.services.v2.alert_service.AlertService.

Covers AlertService:
- list_alerts with pagination
- list_alerts filtered by severity
- acknowledge_alert changes status to acknowledged
- resolve_alert changes status to resolved
"""
from __future__ import annotations

from datetime import datetime, timezone

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession

from app.exceptions import ConflictException, NotFoundException
from app.models.alert import Alert, AlertSeverity, AlertStatus
from app.models.asset import Asset, AssetStatus, AssetType, Platform
from app.services.v2.alert_service import AlertService


# ---------------------------------------------------------------------------
# helpers — fixtures
# ---------------------------------------------------------------------------
@pytest_asyncio.fixture
async def alert_service(db_session: AsyncSession) -> AlertService:
    return AlertService(db_session)


@pytest_asyncio.fixture
async def seeded_alerts(db_session: AsyncSession) -> list[Alert]:
    """Seed 5 alerts: 2 P1, 2 P2, 1 P3 — mix of active and acknowledged."""
    assets = [
        Asset(name="alert-host-1", asset_type=AssetType.HOST, platform=Platform.PHYSICAL,
              status=AssetStatus.RUNNING, ip_address="10.0.2.1"),
        Asset(name="alert-host-2", asset_type=AssetType.HOST, platform=Platform.PHYSICAL,
              status=AssetStatus.RUNNING, ip_address="10.0.2.2"),
    ]
    for a in assets:
        db_session.add(a)
    await db_session.flush()

    alerts = [
        Alert(title="CPU Critical on host-1", severity=AlertSeverity.P1,
              status=AlertStatus.ACTIVE, source="prometheus", asset_id=assets[0].id),
        Alert(title="Memory Critical on host-1", severity=AlertSeverity.P1,
              status=AlertStatus.ACKNOWLEDGED, source="prometheus", asset_id=assets[0].id,
              acknowledged_by="admin", acknowledged_at=datetime.now(timezone.utc)),
        Alert(title="Disk Warning on host-2", severity=AlertSeverity.P2,
              status=AlertStatus.ACTIVE, source="prometheus", asset_id=assets[1].id),
        Alert(title="Network Latency on host-2", severity=AlertSeverity.P2,
              status=AlertStatus.ACTIVE, source="prometheus", asset_id=assets[1].id),
        Alert(title="Minor Warning on host-1", severity=AlertSeverity.P3,
              status=AlertStatus.RESOLVED, source="prometheus", asset_id=assets[0].id,
              resolved_by="admin", resolved_at=datetime.now(timezone.utc),
              resolution_notes="Fixed"),
    ]
    for al in alerts:
        db_session.add(al)
    await db_session.flush()
    return alerts


# ---------------------------------------------------------------------------
# test_list_alerts_paginated
# ---------------------------------------------------------------------------
class TestListAlertsPaginated:
    """Alert listing with pagination."""

    @pytest.mark.asyncio
    async def test_list_alerts_paginated(
        self, alert_service: AlertService, seeded_alerts: list[Alert]
    ):
        """list_alerts(page=1, page_size=2) returns first 2 alerts and total=5."""
        result = await alert_service.list_alerts(page=1, page_size=2)
        assert result["total"] == 5
        assert len(result["items"]) == 2

    @pytest.mark.asyncio
    async def test_list_alerts_paginated_second_page(
        self, alert_service: AlertService, seeded_alerts: list[Alert]
    ):
        """list_alerts(page=2, page_size=2) returns next 2 alerts."""
        result = await alert_service.list_alerts(page=2, page_size=2)
        assert result["total"] == 5
        assert len(result["items"]) == 2

    @pytest.mark.asyncio
    async def test_list_alerts_paginated_last_page(
        self, alert_service: AlertService, seeded_alerts: list[Alert]
    ):
        """list_alerts(page=3, page_size=2) returns the remaining 1 alert."""
        result = await alert_service.list_alerts(page=3, page_size=2)
        assert result["total"] == 5
        assert len(result["items"]) == 1

    @pytest.mark.asyncio
    async def test_list_alerts_empty_db(
        self, alert_service: AlertService, db_session: AsyncSession
    ):
        """list_alerts on empty db returns zero total and empty list."""
        result = await alert_service.list_alerts()
        assert result["total"] == 0
        assert len(result["items"]) == 0


# ---------------------------------------------------------------------------
# test_list_alerts_filtered_by_severity
# ---------------------------------------------------------------------------
class TestListAlertsFilteredBySeverity:
    """Filter alerts by severity level."""

    @pytest.mark.asyncio
    async def test_list_alerts_filtered_by_severity(
        self, alert_service: AlertService, seeded_alerts: list[Alert]
    ):
        """Filter by severity=P1 returns both P1 alerts (active + acknowledged)."""
        result = await alert_service.list_alerts(filters={"severity": "P1"})
        assert result["total"] == 2
        for item in result["items"]:
            assert item.severity == AlertSeverity.P1

    @pytest.mark.asyncio
    async def test_list_alerts_filtered_by_severity_p2(
        self, alert_service: AlertService, seeded_alerts: list[Alert]
    ):
        """Filter by severity=P2 returns only P2 alerts."""
        result = await alert_service.list_alerts(filters={"severity": "P2"})
        assert result["total"] == 2
        for item in result["items"]:
            assert item.severity == AlertSeverity.P2

    @pytest.mark.asyncio
    async def test_list_alerts_filtered_by_severity_p4_empty(
        self, alert_service: AlertService, seeded_alerts: list[Alert]
    ):
        """Filter by severity=P4 returns no results."""
        result = await alert_service.list_alerts(filters={"severity": "P4"})
        assert result["total"] == 0


# ---------------------------------------------------------------------------
# test_acknowledge_alert
# ---------------------------------------------------------------------------
class TestAcknowledgeAlert:
    """Acknowledge alert lifecycle."""

    @pytest.mark.asyncio
    async def test_acknowledge_alert(
        self, alert_service: AlertService, seeded_alerts: list[Alert]
    ):
        """Acknowledge an active alert changes its status to acknowledged."""
        active_alert = seeded_alerts[0]
        assert active_alert.status == AlertStatus.ACTIVE

        result = await alert_service.acknowledge_alert(
            active_alert.id, user_id="test-user", notes="Investigating"
        )
        assert result["status"] == "acknowledged"
        assert result["acknowledged_by"] == "test-user"

    @pytest.mark.asyncio
    async def test_acknowledge_already_acknowledged_raises(
        self, alert_service: AlertService, seeded_alerts: list[Alert]
    ):
        """Acknowledging an already acknowledged alert raises ConflictException."""
        ack_alert = seeded_alerts[1]
        assert ack_alert.status == AlertStatus.ACKNOWLEDGED

        with pytest.raises(ConflictException):
            await alert_service.acknowledge_alert(ack_alert.id, user_id="test-user")

    @pytest.mark.asyncio
    async def test_acknowledge_not_found_raises(
        self, alert_service: AlertService, db_session: AsyncSession
    ):
        """Acknowledging a nonexistent alert raises NotFoundException."""
        with pytest.raises(NotFoundException):
            await alert_service.acknowledge_alert(99999, user_id="test-user")


# ---------------------------------------------------------------------------
# test_resolve_alert
# ---------------------------------------------------------------------------
class TestResolveAlert:
    """Resolve alert lifecycle."""

    @pytest.mark.asyncio
    async def test_resolve_alert(
        self, alert_service: AlertService, seeded_alerts: list[Alert]
    ):
        """Resolve an active alert changes its status to resolved."""
        active_alert = seeded_alerts[0]

        result = await alert_service.resolve_alert(
            active_alert.id, user_id="test-user",
            resolution_notes="Scaled up instance"
        )
        assert result["status"] == "resolved"
        assert result["resolved_by"] == "test-user"
        assert result["resolution_notes"] == "Scaled up instance"

    @pytest.mark.asyncio
    async def test_resolve_already_resolved_raises(
        self, alert_service: AlertService, seeded_alerts: list[Alert]
    ):
        """Resolving an already resolved alert raises ConflictException."""
        resolved_alert = seeded_alerts[4]
        assert resolved_alert.status == AlertStatus.RESOLVED

        with pytest.raises(ConflictException):
            await alert_service.resolve_alert(
                resolved_alert.id, user_id="test-user",
                resolution_notes="Already fixed"
            )

    @pytest.mark.asyncio
    async def test_resolve_empty_notes_raises(
        self, alert_service: AlertService, seeded_alerts: list[Alert]
    ):
        """Resolving with empty notes raises ValidationException."""
        from app.exceptions import ValidationException
        active_alert = seeded_alerts[0]

        with pytest.raises(ValidationException):
            await alert_service.resolve_alert(
                active_alert.id, user_id="test-user", resolution_notes="  "
            )
