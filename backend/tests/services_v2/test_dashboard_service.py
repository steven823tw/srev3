# -*- coding: utf-8 -*-
"""Tests for app.services.v2.dashboard_service.DashboardService

Covers DashboardService:
- get_overview() returns all required fields
- get_overview() counts are correct with seeded data
- get_overview() with no data returns safe defaults
- get_trend_predictions() returns a list (may be empty)
- get_recent_operations() returns operations
- get_platform_health() returns all platforms
"""
from __future__ import annotations

from datetime import datetime, timezone

import pytest
import pytest_asyncio

from app.models.alert import Alert, AlertSeverity, AlertStatus
from app.models.asset import Asset, AssetStatus, AssetType, Platform
from app.models.operation import Operation, OperationStatus
from app.models.platform import PlatformRecord


# ---------------------------------------------------------------------------
# helpers — seed fixtures specific to dashboard tests
# ---------------------------------------------------------------------------
@pytest_asyncio.fixture
async def _dashboard_data(db_session):
    """Seed platforms, assets, alerts, and operations for dashboard tests."""
    # Two platforms
    p1 = PlatformRecord(name="prod-vsphere", platform_type="vsphere", host="10.0.0.1")
    p2 = PlatformRecord(name="prod-kvm", platform_type="kvm", host="10.0.0.2")
    db_session.add_all([p1, p2])
    await db_session.flush()

    # 4 assets: 2 VMs + 1 HOST + 1 DATABASE across 2 platforms
    assets = [
        Asset(name="web-01", asset_type=AssetType.VM, platform=Platform.VSPHERE,
              status=AssetStatus.RUNNING, ip_address="10.0.1.1"),
        Asset(name="web-02", asset_type=AssetType.VM, platform=Platform.VSPHERE,
              status=AssetStatus.RUNNING, ip_address="10.0.1.2"),
        Asset(name="esxi-01", asset_type=AssetType.HOST, platform=Platform.VSPHERE,
              status=AssetStatus.RUNNING, ip_address="10.0.1.10"),
        Asset(name="db-01", asset_type=AssetType.DATABASE, platform=Platform.OPENSTACK,
              status=AssetStatus.STOPPED, ip_address="10.0.2.1"),
    ]
    for a in assets:
        db_session.add(a)
    await db_session.flush()

    # 2 alerts: 1 P1 active, 1 P2 active
    alerts = [
        Alert(title="CPU high", severity=AlertSeverity.P1, status=AlertStatus.ACTIVE,
              source="prometheus", asset_id=assets[0].id),
        Alert(title="Disk low", severity=AlertSeverity.P2, status=AlertStatus.ACTIVE,
              source="prometheus", asset_id=assets[3].id),
    ]
    for al in alerts:
        db_session.add(al)
    await db_session.flush()

    # 3 operations: 2 completed, 1 pending
    ops = [
        Operation(title="Patch web-01", status=OperationStatus.COMPLETED, created_by="admin"),
        Operation(title="Restart db-01", status=OperationStatus.COMPLETED, created_by="admin"),
        Operation(title="Migrate VM", status=OperationStatus.PENDING, created_by="operator"),
    ]
    for op in ops:
        db_session.add(op)
    await db_session.flush()

    return {"platforms": [p1, p2], "assets": assets, "alerts": alerts, "operations": ops}


# ---------------------------------------------------------------------------
# get_overview()
# ---------------------------------------------------------------------------
class TestGetOverview:
    """Tests for DashboardService.get_overview()."""

    @pytest.mark.asyncio
    async def test_get_overview_returns_all_required_fields(self, db_session, _dashboard_data):
        """get_overview() returns an object with all expected top-level fields."""
        from app.services.v2.dashboard_service import DashboardService

        service = DashboardService(db_session)
        overview = await service.get_overview()

        # Verify each expected attribute exists
        assert hasattr(overview, "total_assets")
        assert hasattr(overview, "assets_by_type")
        assert hasattr(overview, "assets_by_status")
        assert hasattr(overview, "active_alerts")
        assert hasattr(overview, "alerts_by_severity")
        assert hasattr(overview, "recent_operations")
        assert hasattr(overview, "operations_pending_approval")

    @pytest.mark.asyncio
    async def test_get_overview_counts_are_correct_with_seeded_data(self, db_session, _dashboard_data):
        """Counts in the overview match the seeded data exactly."""
        from app.services.v2.dashboard_service import DashboardService

        service = DashboardService(db_session)
        overview = await service.get_overview()

        # 4 seeded assets
        assert overview.total_assets == 4

        # 2 active alerts
        assert overview.active_alerts == 2

        # 1 pending operation
        assert overview.operations_pending_approval == 1

        # assets_by_type breakdown
        by_type = {item.asset_type: item.count for item in overview.assets_by_type}
        assert by_type["vm"] == 2
        assert by_type["host"] == 1
        assert by_type["database"] == 1

        # assets_by_status breakdown
        by_status = {item.status: item.count for item in overview.assets_by_status}
        assert by_status["running"] == 3
        assert by_status["stopped"] == 1

        # alerts_by_severity breakdown
        by_sev = {item.severity: item.count for item in overview.alerts_by_severity}
        assert by_sev["P1"] == 1
        assert by_sev["P2"] == 1

        assert len(overview.recent_operations) == 3

    @pytest.mark.asyncio
    async def test_get_overview_with_no_data_returns_defaults(self, db_session):
        """With an empty database, get_overview() returns zeroed defaults, not errors."""
        from app.services.v2.dashboard_service import DashboardService

        service = DashboardService(db_session)
        overview = await service.get_overview()

        assert overview.total_assets == 0
        assert overview.active_alerts == 0
        assert overview.operations_pending_approval == 0
        assert overview.assets_by_type == []
        assert overview.assets_by_status == []
        assert overview.alerts_by_severity == []
        assert overview.recent_operations == []


# ---------------------------------------------------------------------------
# get_trend_predictions()
# ---------------------------------------------------------------------------
class TestGetTrendPredictions:
    """Tests for DashboardService.get_trend_predictions()."""

    @pytest.mark.asyncio
    async def test_get_trend_predictions_returns_list(self, db_session, _dashboard_data):
        """get_trend_predictions() returns a list (may be empty when no history)."""
        from app.services.v2.dashboard_service import DashboardService

        service = DashboardService(db_session)
        result = await service.get_trend_predictions()

        assert isinstance(result, list)

    @pytest.mark.asyncio
    async def test_get_trend_predictions_items_have_expected_fields(self, db_session, _dashboard_data):
        """Each prediction item has timestamp and value fields."""
        from app.services.v2.dashboard_service import DashboardService

        service = DashboardService(db_session)
        result = await service.get_trend_predictions()

        # The list may be empty if the engine predicts nothing, but if non-empty
        # items must carry the expected keys.
        for item in result:
            assert "timestamp" in item
            assert "value" in item


# ---------------------------------------------------------------------------
# get_recent_operations()
# ---------------------------------------------------------------------------
class TestGetRecentOperations:
    """Tests for DashboardService.get_recent_operations()."""

    @pytest.mark.asyncio
    async def test_get_recent_operations_returns_operations(self, db_session, _dashboard_data):
        """get_recent_operations() returns a list with the seeded operations."""
        from app.services.v2.dashboard_service import DashboardService

        service = DashboardService(db_session)
        result = await service.get_recent_operations()

        assert isinstance(result, list)
        assert len(result) == 3

    @pytest.mark.asyncio
    async def test_get_recent_operations_returns_empty_when_no_operations(self, db_session):
        """get_recent_operations() returns an empty list when no operations exist."""
        from app.services.v2.dashboard_service import DashboardService

        service = DashboardService(db_session)
        result = await service.get_recent_operations()

        assert result == []


# ---------------------------------------------------------------------------
# get_platform_health()
# ---------------------------------------------------------------------------
class TestGetPlatformHealth:
    """Tests for DashboardService.get_platform_health()."""

    @pytest.mark.asyncio
    async def test_get_platform_health_returns_all_platforms(self, db_session, _dashboard_data):
        """get_platform_health() returns one entry per registered platform."""
        from app.services.v2.dashboard_service import DashboardService

        service = DashboardService(db_session)
        result = await service.get_platform_health()

        assert isinstance(result, list)
        assert len(result) == 2

        names = {p["name"] for p in result}
        assert names == {"prod-vsphere", "prod-kvm"}

    @pytest.mark.asyncio
    async def test_get_platform_health_entries_have_status_field(self, db_session, _dashboard_data):
        """Each platform health entry has at least a status field."""
        from app.services.v2.dashboard_service import DashboardService

        service = DashboardService(db_session)
        result = await service.get_platform_health()

        for entry in result:
            assert "status" in entry
