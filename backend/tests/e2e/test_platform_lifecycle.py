# -*- coding: utf-8 -*-
"""End-to-end tests for the full platform lifecycle.

Covers the complete flow of registering a platform, testing
connection, syncing devices, listing/getting/updating, and finally
deleting — all through the V2 service layer.
"""
from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest
import pytest_asyncio

from app.adapters.factory import AdapterFactory
from app.models.asset import Asset, AssetStatus, AssetType, Platform
from app.models.platform import PlatformRecord
from app.platforms import AdapterResult, PlatformAdapter, PlatformType
from app.platforms.factory import _adapter_classes as _platform_registry, register_adapter


# ---------------------------------------------------------------------------
# helpers — mock adapters (reused across platform lifecycle tests)
# ---------------------------------------------------------------------------
class _MockAdapter(PlatformAdapter):
    """Minimal concrete PlatformAdapter returning canned results."""

    def __init__(self, config: dict | None = None):
        super().__init__(config)
        self.test_connection_result = AdapterResult(
            success=True, data={"version": "7.0"}
        )
        self.sync_devices_result = AdapterResult(
            success=True,
            data={
                "devices": [
                    {"name": "mock-vm-1", "asset_type": "vm", "ip_address": "10.0.0.1"},
                    {"name": "mock-vm-2", "asset_type": "vm", "ip_address": "10.0.0.2"},
                ]
            },
        )
        self.test_connection_called = False
        self.sync_devices_called = False

    @property
    def platform_type(self) -> PlatformType:
        return PlatformType.VSPHERE

    async def test_connection(self) -> AdapterResult:
        self.test_connection_called = True
        return self.test_connection_result

    async def sync_devices(self) -> AdapterResult:
        self.sync_devices_called = True
        return self.sync_devices_result

    async def execute(self, operation_id: str, params: dict) -> AdapterResult:
        return AdapterResult(success=True)


class _KvmAdapter(PlatformAdapter):
    """Adapter for KVM platform with a single device."""

    def __init__(self, config: dict | None = None):
        super().__init__(config)

    @property
    def platform_type(self) -> PlatformType:
        return PlatformType.KVM

    async def test_connection(self) -> AdapterResult:
        return AdapterResult(success=True, data={"version": "5.0"})

    async def sync_devices(self) -> AdapterResult:
        return AdapterResult(
            success=True,
            data={"devices": [{"name": "kvm-guest-1", "asset_type": "vm", "ip_address": "10.0.1.1"}]},
        )

    async def execute(self, operation_id: str, params: dict) -> AdapterResult:
        return AdapterResult(success=True)


@pytest_asyncio.fixture(autouse=True)
def _clear_adapter_factory():
    """Ensure the adapter registries are clean before and after each test."""
    AdapterFactory._registry.clear()
    saved = dict(_platform_registry)
    _platform_registry.clear()
    yield
    AdapterFactory._registry.clear()
    _platform_registry.clear()
    _platform_registry.update(saved)


@pytest_asyncio.fixture
def _register_vsphere():
    AdapterFactory.register(PlatformType.VSPHERE, _MockAdapter)
    register_adapter(PlatformType.VSPHERE, _MockAdapter)


@pytest_asyncio.fixture
def _register_kvm():
    AdapterFactory.register(PlatformType.KVM, _KvmAdapter)
    register_adapter(PlatformType.KVM, _KvmAdapter)


def _vsphere_data(**overrides) -> dict:
    """Return minimal valid payload for creating a vSphere platform."""
    data = {
        "name": "vsphere-prod-01",
        "platform_type": "vsphere",
        "host": "10.0.0.1",
        "port": 443,
        "username": "admin",
        "password": "SuperSecret123!",
        "verify_ssl": False,
    }
    data.update(overrides)
    return data


# ---------------------------------------------------------------------------
# Full platform lifecycle
# ---------------------------------------------------------------------------
class TestFullPlatformLifecycle:
    """E2E: create -> test_connection -> sync -> list -> get -> update -> delete."""

    @pytest.mark.asyncio
    async def test_full_platform_lifecycle(self, db_session, _register_vsphere):
        """Register a platform, verify connection, sync assets, read, update, delete.

        This test covers the entire lifecycle of a managed platform through
        the service layer, ensuring each CRUD step works end-to-end.
        """
        from app.services.v2.platform_service import PlatformService

        service = PlatformService(db_session)

        # 1. CREATE — create_platform(data, user_id)
        created = await service.create_platform(data=_vsphere_data(), user_id="test-user")
        assert created.id is not None
        assert created.name == "vsphere-prod-01"
        platform_id = created.id

        # 2. TEST CONNECTION — test_connection(platform_id)
        conn = await service.test_connection(platform_id)
        assert conn["success"] is True
        assert conn["data"] == {"version": "7.0"}

        # 3. SYNC — sync_devices(platform_id)
        summary = await service.sync_devices(platform_id)
        assert summary["success"] is True
        assert summary["devices_synced"] >= 2  # mock returns 2 devices

        # 4. LIST — list_platforms() returns list of namespaces
        platforms = await service.list_platforms()
        names = {p.name for p in platforms}
        assert "vsphere-prod-01" in names

        # 5. GET — get_platform(platform_id)
        fetched = await service.get_platform(platform_id)
        assert fetched is not None
        assert fetched.id == platform_id
        assert fetched.name == "vsphere-prod-01"

        # 6. UPDATE — update_platform(platform_id, data, user_id)
        updated = await service.update_platform(platform_id, data={"name": "vsphere-renamed"}, user_id="test-user")
        assert updated.name == "vsphere-renamed"

        # 7. DELETE — delete_platform(platform_id)
        await service.delete_platform(platform_id)
        fetched_after = await service.get_platform(platform_id)
        assert fetched_after is None  # not found after delete


# ---------------------------------------------------------------------------
# Sync creates Asset records
# ---------------------------------------------------------------------------
class TestPlatformSyncCreatesAssets:
    """E2E: syncing a platform creates Asset records in the database."""

    @pytest.mark.asyncio
    async def test_platform_sync_creates_assets(self, db_session, _register_vsphere):
        """After sync_devices(), Asset rows matching the adapter devices exist."""
        from app.services.v2.platform_service import PlatformService
        from sqlalchemy import select

        service = PlatformService(db_session)
        created = await service.create_platform(data=_vsphere_data(), user_id="test-user")
        platform_id = created.id

        # Pre-sync: no assets with the mock-adapter names
        before = (await db_session.execute(select(Asset))).scalars().all()
        before_names = {a.name for a in before}
        assert "mock-vm-1" not in before_names

        # Sync
        await service.sync_devices(platform_id)

        # Post-sync: mock-vm-1 and mock-vm-2 exist
        after = (await db_session.execute(select(Asset))).scalars().all()
        after_names = {a.name for a in after}
        assert "mock-vm-1" in after_names
        assert "mock-vm-2" in after_names


# ---------------------------------------------------------------------------
# Multi-platform isolation
# ---------------------------------------------------------------------------
class TestMultiplePlatformsIsolated:
    """E2E: vSphere and KVM platforms produce separate asset counts."""

    @pytest.mark.asyncio
    async def test_multiple_platforms_isolated(
        self, db_session, _register_vsphere, _register_kvm
    ):
        """Registering vSphere and KVM and syncing each produces distinct assets."""
        from app.services.v2.platform_service import PlatformService
        from sqlalchemy import select

        service = PlatformService(db_session)

        # Create both platforms
        vs = await service.create_platform(
            data=_vsphere_data(name="vs"), user_id="test-user"
        )
        kvm = await service.create_platform(
            data=_vsphere_data(name="kvm-plat", platform_type="kvm", host="10.0.0.2"),
            user_id="test-user",
        )

        # Sync both
        await service.sync_devices(vs.id)
        await service.sync_devices(kvm.id)

        # Verify distinct asset sets
        assets = (await db_session.execute(select(Asset))).scalars().all()
        asset_names = {a.name for a in assets}
        # vSphere mock returns mock-vm-1, mock-vm-2
        assert "mock-vm-1" in asset_names
        assert "mock-vm-2" in asset_names
        # KVM mock returns kvm-guest-1
        assert "kvm-guest-1" in asset_names

        # Verify platforms are distinct records
        platforms = await service.list_platforms()
        assert len(platforms) == 2
        plat_names = {p.name for p in platforms}
        assert plat_names == {"vs", "kvm-plat"}
