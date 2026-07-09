# -*- coding: utf-8 -*-
"""Tests for app.services.v2.platform_service.PlatformService

Covers PlatformService:
- list_platforms() returns empty list when no platforms exist
- create_platform() persists a record with the supplied fields
- create_platform() encrypts the password before storage
- get_platform() returns the correct platform record
- update_platform() modifies scalar fields
- update_platform() re-encrypts password when changed
- test_connection() delegates to the adapter and returns success / failure
- sync_devices() delegates to the adapter and upserts assets
- sync_devices() upserts existing assets (match by name) without duplicates
- delete_platform() removes the record from the database
- get_inventory_summary() aggregates counts from every registered platform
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
# helpers — mock adapter
# ---------------------------------------------------------------------------
class _MockAdapter(PlatformAdapter):
    """Minimal concrete PlatformAdapter whose behaviour can be overridden per-test."""

    def __init__(self, config: dict | None = None):
        super().__init__(config)
        self.test_connection_result = AdapterResult(success=True, data={"version": "7.0"})
        self.sync_devices_result = AdapterResult(
            success=True,
            data={"devices": [{"name": "mock-vm-1", "asset_type": "vm", "ip_address": "10.0.0.1"}]},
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


class _FailingAdapter(PlatformAdapter):
    """Adapter whose test_connection always fails."""

    @property
    def platform_type(self) -> PlatformType:
        return PlatformType.KVM

    async def test_connection(self) -> AdapterResult:
        return AdapterResult(success=False, error="connection refused")

    async def sync_devices(self) -> AdapterResult:
        return AdapterResult(success=False, error="connection refused")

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
def _register_mock_adapter():
    """Register _MockAdapter under VSPHERE for tests that need it."""
    AdapterFactory.register(PlatformType.VSPHERE, _MockAdapter)
    register_adapter(PlatformType.VSPHERE, _MockAdapter)


@pytest_asyncio.fixture
def _register_failing_adapter():
    """Register _FailingAdapter under KVM for failure-path tests."""
    AdapterFactory.register(PlatformType.KVM, _FailingAdapter)
    register_adapter(PlatformType.KVM, _FailingAdapter)


# ---------------------------------------------------------------------------
# _platform_data helper
# ---------------------------------------------------------------------------
def _valid_platform_data(**overrides) -> dict:
    """Return a minimal valid payload for create_platform()."""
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
# list_platforms()
# ---------------------------------------------------------------------------
class TestListPlatforms:
    """Tests for PlatformService.list_platforms()."""

    @pytest.mark.asyncio
    async def test_list_platforms_returns_empty_when_no_platforms(self, db_session):
        """With zero records in the platforms table, list_platforms() returns []."""
        from app.services.v2.platform_service import PlatformService

        service = PlatformService(db_session)
        result = await service.list_platforms()

        assert result == []

    @pytest.mark.asyncio
    async def test_list_platforms_returns_all_records(self, db_session):
        """After inserting two platforms, list_platforms() returns both."""
        from app.services.v2.platform_service import PlatformService

        p1 = PlatformRecord(name="p1", platform_type="vsphere", host="10.0.0.1")
        p2 = PlatformRecord(name="p2", platform_type="kvm", host="10.0.0.2")
        db_session.add_all([p1, p2])
        await db_session.flush()

        service = PlatformService(db_session)
        result = await service.list_platforms()

        names = {p.name for p in result}
        assert names == {"p1", "p2"}
        assert len(result) == 2


# ---------------------------------------------------------------------------
# create_platform()
# ---------------------------------------------------------------------------
class TestCreatePlatform:
    """Tests for PlatformService.create_platform()."""

    @pytest.mark.asyncio
    async def test_create_platform_persists_record(self, db_session):
        """create_platform() returns a PlatformRecord with the supplied field values."""
        from app.services.v2.platform_service import PlatformService

        service = PlatformService(db_session)
        data = _valid_platform_data()
        result = await service.create_platform(data)

        assert result.id is not None
        assert result.name == "vsphere-prod-01"
        assert result.platform_type == "vsphere"
        assert result.host == "10.0.0.1"
        assert result.port == 443
        assert result.username == "admin"

    @pytest.mark.asyncio
    async def test_create_platform_encrypts_password(self, db_session):
        """The password field in the DB must NOT be the plaintext value."""
        from app.services.v2.platform_service import PlatformService

        plain = "SuperSecret123!"
        service = PlatformService(db_session)
        data = _valid_platform_data(password=plain)
        result = await service.create_platform(data)

        # Re-read from DB to bypass any in-memory caching
        from sqlalchemy import select

        stmt = select(PlatformRecord).where(PlatformRecord.id == result.id)
        db_record = (await db_session.execute(stmt)).scalar_one()

        assert db_record.id is not None
        stored = getattr(db_record, "password", None) or getattr(db_record, "encrypted_password", None)
        assert stored is not None, "PlatformRecord must store an encrypted password attribute"
        assert stored != plain, "Password must be encrypted — plaintext must not appear in DB"


# ---------------------------------------------------------------------------
# get_platform()
# ---------------------------------------------------------------------------
class TestGetPlatform:
    """Tests for PlatformService.get_platform()."""

    @pytest.mark.asyncio
    async def test_get_platform_returns_correct_record(self, db_session):
        """get_platform(id) returns the platform matching the given id."""
        from app.services.v2.platform_service import PlatformService

        p = PlatformRecord(name="target", platform_type="vsphere", host="10.0.0.5")
        db_session.add(p)
        await db_session.flush()

        service = PlatformService(db_session)
        result = await service.get_platform(p.id)

        assert result is not None
        assert result.id == p.id
        assert result.name == "target"
        assert result.host == "10.0.0.5"

    @pytest.mark.asyncio
    async def test_get_platform_returns_none_for_missing_id(self, db_session):
        """get_platform() returns None when no record matches the id."""
        from app.services.v2.platform_service import PlatformService

        service = PlatformService(db_session)
        result = await service.get_platform(9999)

        assert result is None


# ---------------------------------------------------------------------------
# update_platform()
# ---------------------------------------------------------------------------
class TestUpdatePlatform:
    """Tests for PlatformService.update_platform()."""

    @pytest.mark.asyncio
    async def test_update_platform_modifies_fields(self, db_session):
        """update_platform() updates scalar fields on the record."""
        from app.services.v2.platform_service import PlatformService

        p = PlatformRecord(name="old", platform_type="vsphere", host="10.0.0.1", port=443)
        db_session.add(p)
        await db_session.flush()

        service = PlatformService(db_session)
        updated = await service.update_platform(p.id, {"name": "new", "port": 8443})

        assert updated.name == "new"
        assert updated.port == 8443

    @pytest.mark.asyncio
    async def test_update_platform_reencrypts_password_when_changed(self, db_session):
        """When the update payload includes a new password it must be encrypted."""
        from app.services.v2.platform_service import PlatformService
        from sqlalchemy import select

        p = PlatformRecord(name="u", platform_type="vsphere", host="10.0.0.1")
        db_session.add(p)
        await db_session.flush()

        service = PlatformService(db_session)
        new_secret = "BrandNewSecret99!"
        await service.update_platform(p.id, {"password": new_secret})

        # Re-read from DB
        stmt = select(PlatformRecord).where(PlatformRecord.id == p.id)
        db_record = (await db_session.execute(stmt)).scalar_one()

        stored = getattr(db_record, "password", None) or getattr(db_record, "encrypted_password", None)
        assert stored != new_secret, "Updated password must be encrypted before storage"


# ---------------------------------------------------------------------------
# test_connection()
# ---------------------------------------------------------------------------
class TestTestConnection:
    """Tests for PlatformService.test_connection()."""

    @pytest.mark.asyncio
    async def test_test_connection_success(self, db_session, _register_mock_adapter):
        """test_connection() returns True and adapter data when the adapter succeeds."""
        from app.services.v2.platform_service import PlatformService

        p = PlatformRecord(name="ok", platform_type="vsphere", host="10.0.0.1")
        db_session.add(p)
        await db_session.flush()

        service = PlatformService(db_session)
        result = await service.test_connection(p.id)

        assert result["success"] is True
        assert result["data"] == {"version": "7.0"}

    @pytest.mark.asyncio
    async def test_test_connection_failure(self, db_session, _register_failing_adapter):
        """test_connection() returns False and the error message when adapter fails."""
        from app.services.v2.platform_service import PlatformService

        p = PlatformRecord(name="fail", platform_type="kvm", host="10.0.0.2")
        db_session.add(p)
        await db_session.flush()

        service = PlatformService(db_session)
        result = await service.test_connection(p.id)

        assert result["success"] is False
        assert "connection refused" in result["error"]


# ---------------------------------------------------------------------------
# sync_devices()
# ---------------------------------------------------------------------------
class TestSyncDevices:
    """Tests for PlatformService.sync_devices()."""

    @pytest.mark.asyncio
    async def test_sync_devices_delegates_to_adapter(self, db_session, _register_mock_adapter):
        """sync_devices() calls adapter.sync_devices() and returns the result summary."""
        from app.services.v2.platform_service import PlatformService

        p = PlatformRecord(name="sync", platform_type="vsphere", host="10.0.0.1")
        db_session.add(p)
        await db_session.flush()

        service = PlatformService(db_session)
        summary = await service.sync_devices(p.id)

        assert summary["success"] is True
        assert summary["devices_synced"] >= 1

    @pytest.mark.asyncio
    async def test_sync_devices_upserts_new_assets(self, db_session, _register_mock_adapter):
        """sync_devices() creates new Asset records for devices returned by the adapter."""
        from app.services.v2.platform_service import PlatformService
        from sqlalchemy import select

        p = PlatformRecord(name="sync-upsert", platform_type="vsphere", host="10.0.0.1")
        db_session.add(p)
        await db_session.flush()

        service = PlatformService(db_session)
        await service.sync_devices(p.id)

        stmt = select(Asset).where(Asset.name == "mock-vm-1")
        asset = (await db_session.execute(stmt)).scalar_one_or_none()

        assert asset is not None
        assert asset.asset_type == AssetType.VM
        assert asset.status == AssetStatus.RUNNING
        assert asset.ip_address == "10.0.0.1"

    @pytest.mark.asyncio
    async def test_sync_devices_upserts_existing_assets_no_duplicates(self, db_session, _register_mock_adapter):
        """When an asset with the same name already exists, sync_devices() updates it rather than duplicating."""
        from app.services.v2.platform_service import PlatformService
        from sqlalchemy import select

        p = PlatformRecord(name="sync-existing", platform_type="vsphere", host="10.0.0.1")
        db_session.add(p)
        await db_session.flush()

        # Pre-existing asset with the same name that the adapter will return
        existing = Asset(
            name="mock-vm-1",
            asset_type=AssetType.VM,
            platform=Platform.VSPHERE,
            status=AssetStatus.STOPPED,
            ip_address="192.168.0.1",
        )
        db_session.add(existing)
        await db_session.flush()
        existing_id = existing.id

        service = PlatformService(db_session)
        await service.sync_devices(p.id)

        # Still only one asset with that name
        stmt = select(Asset).where(Asset.name == "mock-vm-1")
        assets = (await db_session.execute(stmt)).scalars().all()
        assert len(assets) == 1
        assert assets[0].id == existing_id
        # Fields should have been refreshed
        assert assets[0].status == AssetStatus.RUNNING


# ---------------------------------------------------------------------------
# delete_platform()
# ---------------------------------------------------------------------------
class TestDeletePlatform:
    """Tests for PlatformService.delete_platform()."""

    @pytest.mark.asyncio
    async def test_delete_platform_removes_record(self, db_session):
        """delete_platform() removes the record; a subsequent get_platform() returns None."""
        from app.services.v2.platform_service import PlatformService
        from sqlalchemy import select

        p = PlatformRecord(name="doomed", platform_type="vsphere", host="10.0.0.1")
        db_session.add(p)
        await db_session.flush()

        service = PlatformService(db_session)
        await service.delete_platform(p.id)

        stmt = select(PlatformRecord).where(PlatformRecord.id == p.id)
        assert (await db_session.execute(stmt)).scalar_one_or_none() is None


# ---------------------------------------------------------------------------
# get_inventory_summary()
# ---------------------------------------------------------------------------
class TestGetInventorySummary:
    """Tests for PlatformService.get_inventory_summary()."""

    @pytest.mark.asyncio
    async def test_get_inventory_summary_aggregates_all_platforms(self, db_session, _register_mock_adapter):
        """get_inventory_summary() returns one entry per platform with correct device counts."""
        from app.services.v2.platform_service import PlatformService

        p1 = PlatformRecord(name="v1", platform_type="vsphere", host="10.0.0.1")
        p2 = PlatformRecord(name="v2", platform_type="vsphere", host="10.0.0.2")
        db_session.add_all([p1, p2])
        await db_session.flush()

        service = PlatformService(db_session)
        summary = await service.get_inventory_summary()

        assert "platforms" in summary
        assert len(summary["platforms"]) == 2
        platform_names = {p["name"] for p in summary["platforms"]}
        assert platform_names == {"v1", "v2"}

    @pytest.mark.asyncio
    async def test_get_inventory_summary_total_vms_counts_across_platforms(self, db_session, _register_mock_adapter):
        """The total_vms in the summary equals the sum of per-platform device counts."""
        from app.services.v2.platform_service import PlatformService

        p = PlatformRecord(name="v", platform_type="vsphere", host="10.0.0.1")
        db_session.add(p)
        await db_session.flush()

        service = PlatformService(db_session)
        # Sync creates assets with platform=Platform.VSPHERE
        await service.sync_devices(p.id)
        summary = await service.get_inventory_summary()

        # With the mock adapter returning 1 vm, total_vms must equal 1
        assert summary["total_vms"] == 1
