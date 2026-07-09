# -*- coding: utf-8 -*-
"""Tests for app.services.v2.resource_service.ResourceService.

Covers ResourceService:
- list_resources with pagination
- list_resources filtered by platform, asset_type, status, search
- get_resource returns single record
- get_resource_stats returns aggregation
- get_vm_distribution groups by platform and status
"""
from __future__ import annotations

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.asset import Asset, AssetStatus, AssetType, Platform
from app.models.platform import PlatformRecord
from app.services.v2.resource_service import ResourceService


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------

def _make_asset(name: str, platform: Platform = Platform.VSPHERE,
                asset_type: AssetType = AssetType.VM,
                status: AssetStatus = AssetStatus.RUNNING) -> Asset:
    return Asset(name=name, asset_type=asset_type, platform=platform,
                 status=status, ip_address="10.0.0.1")


# ---------------------------------------------------------------------------
# TestListResources
# ---------------------------------------------------------------------------

class TestListResources:
    """Resource listing with pagination and filters."""

    @pytest.mark.asyncio
    async def test_list_resources_returns_paginated_results(self, db_session, seed_assets):
        """list_resources() returns a dict with items and total keys."""
        service = ResourceService(db_session)
        result = await service.list_resources()

        assert "items" in result
        assert "total" in result
        assert result["total"] == 3
        assert len(result["items"]) == 3

    @pytest.mark.asyncio
    async def test_list_resources_filters_by_platform_id(self, db_session):
        """Filtering by platform_id returns only assets for that platform."""
        vs = PlatformRecord(name="vs", platform_type="vsphere", host="10.0.0.1")
        kvm = PlatformRecord(name="kvm", platform_type="kvm", host="10.0.0.2")
        db_session.add_all([vs, kvm])
        await db_session.flush()

        db_session.add_all([
            _make_asset(name="vm-a", platform=Platform.VSPHERE),
            _make_asset(name="vm-b", platform=Platform.VSPHERE),
            _make_asset(name="kvm-a", platform=Platform.OPENSTACK),
        ])
        await db_session.flush()

        service = ResourceService(db_session)
        result = await service.list_resources(filters={"platform_id": vs.id})

        assert result["total"] == 2
        for item in result["items"]:
            assert item.platform_type == Platform.VSPHERE.value

    @pytest.mark.asyncio
    async def test_list_resources_filters_by_asset_type(self, db_session, seed_assets):
        """Filtering by asset_type returns only matching assets."""
        service = ResourceService(db_session)
        result = await service.list_resources(filters={"asset_type": "vm"})

        assert result["total"] == 1
        assert result["items"][0].asset_type == AssetType.VM

    @pytest.mark.asyncio
    async def test_list_resources_filters_by_status(self, db_session, seed_assets):
        """Filtering by status returns only matching assets."""
        service = ResourceService(db_session)
        result = await service.list_resources(filters={"status": "running"})

        assert result["total"] == 3
        for item in result["items"]:
            assert item.status == AssetStatus.RUNNING

    @pytest.mark.asyncio
    async def test_list_resources_searches_by_name_ilike(self, db_session, seed_assets):
        """Searching by name (case-insensitive ILIKE) returns matching assets."""
        service = ResourceService(db_session)
        result = await service.list_resources(filters={"search": "web"})

        assert result["total"] == 1
        assert "web" in result["items"][0].name.lower()

    @pytest.mark.asyncio
    async def test_list_resources_pagination_page_and_page_size(self, db_session, seed_assets):
        """page and page_size parameters control which slice of results is returned."""
        service = ResourceService(db_session)

        page1 = await service.list_resources(page=1, page_size=2)
        assert page1["total"] == 3
        assert len(page1["items"]) == 2

        page2 = await service.list_resources(page=2, page_size=2)
        assert len(page2["items"]) == 1

        ids1 = {a.id for a in page1["items"]}
        ids2 = {a.id for a in page2["items"]}
        assert ids1.isdisjoint(ids2)


# ---------------------------------------------------------------------------
# TestGetResource
# ---------------------------------------------------------------------------

class TestGetResource:
    """Single resource retrieval."""

    @pytest.mark.asyncio
    async def test_get_resource_returns_single_record(self, db_session, seed_assets):
        """get_resource(id) returns the asset matching the id."""
        target = seed_assets[0]
        service = ResourceService(db_session)
        result = await service.get_resource(target.id)

        assert result is not None
        assert result.id == target.id
        assert result.name == target.name

    @pytest.mark.asyncio
    async def test_get_resource_returns_none_for_missing_id(self, db_session, seed_assets):
        """get_resource() returns None when no record matches the id."""
        service = ResourceService(db_session)
        result = await service.get_resource(9999)

        assert result is None


# ---------------------------------------------------------------------------
# TestGetResourceStats
# ---------------------------------------------------------------------------

class TestGetResourceStats:
    """Resource statistics aggregation."""

    @pytest.mark.asyncio
    async def test_get_resource_stats_returns_aggregation(self, db_session, seed_assets):
        """get_resource_stats() returns total count and per-type breakdown."""
        service = ResourceService(db_session)
        stats = await service.get_resource_stats()

        assert stats["total"] == 3
        by_type = {item["asset_type"]: item["count"] for item in stats["by_type"]}
        assert by_type["vm"] == 1
        assert by_type["database"] == 1
        assert by_type["host"] == 1


# ---------------------------------------------------------------------------
# TestGetVmDistribution
# ---------------------------------------------------------------------------

class TestGetVmDistribution:
    """VM distribution grouping."""

    @pytest.mark.asyncio
    async def test_get_vm_distribution_groups_by_platform_and_status(self, db_session):
        """get_vm_distribution returns correct platform×status breakdown."""
        db_session.add_all([
            _make_asset(name="vm-1", platform=Platform.VSPHERE, status=AssetStatus.RUNNING),
            _make_asset(name="vm-2", platform=Platform.VSPHERE, status=AssetStatus.STOPPED),
            _make_asset(name="vm-3", platform=Platform.OPENSTACK, status=AssetStatus.RUNNING),
        ])
        await db_session.flush()

        service = ResourceService(db_session)
        dist = await service.get_vm_distribution()

        lookup = {(d["platform"], d["status"]): d["count"] for d in dist}
        assert lookup.get(("vSphere", "running")) == 1
        assert lookup.get(("vSphere", "stopped")) == 1
        assert lookup.get(("OpenStack", "running")) == 1
