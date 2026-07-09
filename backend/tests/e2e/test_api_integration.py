# -*- coding: utf-8 -*-
"""Full API integration E2E tests.

Exercises the HTTP layer (FastAPI routers) end-to-end: registering a
platform via POST, testing connection, syncing, listing resources, and
verifying the dashboard reflects the seeded data.
"""
from __future__ import annotations

import pytest
import pytest_asyncio

from app.adapters.factory import AdapterFactory
from app.models.asset import Asset, AssetStatus, AssetType, Platform
from app.models.platform import PlatformRecord
from app.platforms import AdapterResult, PlatformAdapter, PlatformType
from app.platforms.factory import register_adapter


# ---------------------------------------------------------------------------
# helpers — mock adapter
# ---------------------------------------------------------------------------
class _MockAdapter(PlatformAdapter):
    """Minimal concrete PlatformAdapter returning canned results."""

    def __init__(self, config: dict | None = None):
        super().__init__(config)

    @property
    def platform_type(self) -> PlatformType:
        return PlatformType.VSPHERE

    async def test_connection(self) -> AdapterResult:
        return AdapterResult(success=True, data={"version": "7.0"})

    async def sync_devices(self) -> AdapterResult:
        return AdapterResult(
            success=True,
            data={
                "devices": [
                    {"name": "api-vm-1", "asset_type": "vm", "ip_address": "10.0.0.1"},
                    {"name": "api-vm-2", "asset_type": "vm", "ip_address": "10.0.0.2"},
                ]
            },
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
    AdapterFactory.register(PlatformType.VSPHERE, _MockAdapter)
    register_adapter(PlatformType.VSPHERE, _MockAdapter)


# ---------------------------------------------------------------------------
# Platform CRUD via API
# ---------------------------------------------------------------------------
class TestApiCreateAndListPlatform:
    """E2E: POST /platforms -> GET /platforms."""

    @pytest.mark.asyncio
    async def test_api_create_and_list_platform(self, client, _register_vsphere):
        """Register a platform via POST, then list and find it in the response."""
        # Create
        payload = {
            "name": "api-vsphere-01",
            "platform_type": "vsphere",
            "host": "10.0.0.1",
            "port": 443,
            "username": "admin",
            "password": "secret",
            "verify_ssl": False,
        }
        resp = await client.post("/api/v1/platforms", json=payload)
        assert resp.status_code == 201
        body = resp.json()
        assert body["name"] == "api-vsphere-01"
        assert body["platform_type"] == "vsphere"
        platform_id = body["id"]
        assert platform_id is not None

        # List
        list_resp = await client.get("/api/v1/platforms")
        assert list_resp.status_code == 200
        list_body = list_resp.json()
        assert list_body["total"] >= 1
        names = {p["name"] for p in list_body["items"]}
        assert "api-vsphere-01" in names


# ---------------------------------------------------------------------------
# Platform test connection via API
# ---------------------------------------------------------------------------
class TestApiPlatformTestConnection:
    """E2E: POST /platforms/{id}/test returns success."""

    @pytest.mark.asyncio
    async def test_api_platform_test_connection(self, client, _register_vsphere):
        """Create a platform, then call the test-connection endpoint."""
        # Create
        payload = {
            "name": "api-vsphere-test",
            "platform_type": "vsphere",
            "host": "10.0.0.1",
            "port": 443,
            "username": "admin",
            "password": "secret",
            "verify_ssl": False,
        }
        create_resp = await client.post("/api/v1/platforms", json=payload)
        assert create_resp.status_code == 201
        platform_id = create_resp.json()["id"]

        # Test connection
        test_resp = await client.post(f"/api/v1/platforms/{platform_id}/test")
        assert test_resp.status_code == 200
        body = test_resp.json()
        assert body["success"] is True
        assert body["data"] == {"version": "7.0"}


# ---------------------------------------------------------------------------
# Resources with filters via API
# ---------------------------------------------------------------------------
class TestApiResourcesWithFilters:
    """E2E: GET /resources?asset_type=vm&status=running returns filtered results."""

    @pytest.mark.asyncio
    async def test_api_resources_with_filters(self, client, db_session):
        """Seed assets directly, then query the resources endpoint with filters."""
        # Seed assets bypassing the platform dependency
        assets = [
            Asset(name="filter-vm-1", asset_type=AssetType.VM, platform=Platform.VSPHERE,
                  status=AssetStatus.RUNNING, ip_address="10.0.1.1"),
            Asset(name="filter-vm-2", asset_type=AssetType.VM, platform=Platform.VSPHERE,
                  status=AssetStatus.STOPPED, ip_address="10.0.1.2"),
            Asset(name="filter-host-1", asset_type=AssetType.HOST, platform=Platform.VSPHERE,
                  status=AssetStatus.RUNNING, ip_address="10.0.1.10"),
        ]
        for a in assets:
            db_session.add(a)
        await db_session.flush()

        # Query all resources (no filter)
        resp_all = await client.get("/api/v1/resources")
        assert resp_all.status_code == 200
        body_all = resp_all.json()
        assert body_all["total"] == 3

        # Filter by asset_type=vm
        resp_vm = await client.get("/api/v1/resources", params={"asset_type": "vm"})
        assert resp_vm.status_code == 200
        body_vm = resp_vm.json()
        assert body_vm["total"] == 2
        for item in body_vm["items"]:
            assert item["asset_type"] == "vm"

        # Filter by status=running
        resp_running = await client.get("/api/v1/resources", params={"status": "running"})
        assert resp_running.status_code == 200
        body_running = resp_running.json()
        assert body_running["total"] == 2
        for item in body_running["items"]:
            assert item["status"] == "running"


# ---------------------------------------------------------------------------
# Dashboard overview via API
# ---------------------------------------------------------------------------
class TestApiDashboardOverview:
    """E2E: GET /dashboard/overview returns live counts."""

    @pytest.mark.asyncio
    async def test_api_dashboard_overview(self, client, db_session):
        """Seed assets + alerts, then verify dashboard overview counts via API."""
        from app.models.alert import Alert, AlertSeverity, AlertStatus

        # Seed assets
        assets = [
            Asset(name="dash-vm-1", asset_type=AssetType.VM, platform=Platform.VSPHERE,
                  status=AssetStatus.RUNNING, ip_address="10.0.1.1"),
            Asset(name="dash-vm-2", asset_type=AssetType.VM, platform=Platform.VSPHERE,
                  status=AssetStatus.STOPPED, ip_address="10.0.1.2"),
        ]
        for a in assets:
            db_session.add(a)
        await db_session.flush()

        # Seed alerts
        alerts = [
            Alert(title="Alert 1", severity=AlertSeverity.P1, status=AlertStatus.ACTIVE,
                  source="prometheus", asset_id=assets[0].id),
        ]
        for al in alerts:
            db_session.add(al)
        await db_session.flush()

        # Query dashboard overview
        resp = await client.get("/api/v1/dashboard/overview")
        assert resp.status_code == 200
        body = resp.json()

        assert body["total_assets"] == 2
        assert body["running_assets"] == 1
        assert body["stopped_assets"] == 1
        assert body["active_alerts"] == 1

        # Verify by_type breakdown
        by_type = {item["asset_type"]: item["count"] for item in body["assets_by_type"]}
        assert by_type["vm"] == 2


# ---------------------------------------------------------------------------
# Full flow via API
# ---------------------------------------------------------------------------
class TestApiFullFlow:
    """E2E: register platform -> sync -> list resources -> dashboard shows data."""

    @pytest.mark.asyncio
    async def test_api_full_flow(self, client, _register_vsphere):
        """The complete happy path through the HTTP API.

        Steps:
        1. POST /platforms — register
        2. POST /platforms/{id}/sync — sync devices
        3. GET /resources — list synced resources
        4. GET /dashboard/overview — verify counts
        """
        # Step 1: Register
        payload = {
            "name": "full-flow-vsphere",
            "platform_type": "vsphere",
            "host": "10.0.0.1",
            "port": 443,
            "username": "admin",
            "password": "secret",
            "verify_ssl": False,
        }
        create_resp = await client.post("/api/v1/platforms", json=payload)
        assert create_resp.status_code == 201
        platform_id = create_resp.json()["id"]

        # Step 2: Sync
        sync_resp = await client.post(f"/api/v1/platforms/{platform_id}/sync")
        assert sync_resp.status_code == 200
        sync_body = sync_resp.json()
        assert sync_body["success"] is True
        assert sync_body["devices_synced"] >= 2  # mock adapter returns 2 devices

        # Step 3: List resources
        resources_resp = await client.get("/api/v1/resources")
        assert resources_resp.status_code == 200
        resources_body = resources_resp.json()
        assert resources_body["total"] >= 2

        resource_names = {item["name"] for item in resources_body["items"]}
        assert "api-vm-1" in resource_names
        assert "api-vm-2" in resource_names

        # Step 4: Dashboard overview
        dash_resp = await client.get("/api/v1/dashboard/overview")
        assert dash_resp.status_code == 200
        dash_body = dash_resp.json()
        assert dash_body["total_assets"] >= 2
        assert dash_body["total_platforms"] >= 1
