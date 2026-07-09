# -*- coding: utf-8 -*-
"""End-to-end tests for cross-platform resource queries.

Covers the ResourceService layer when assets from multiple platforms
are present — full listing, filter chains, and pagination consistency.
"""
from __future__ import annotations

import pytest
import pytest_asyncio

from app.models.asset import Asset, AssetStatus, AssetType, Platform


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------
def _make_asset(**overrides) -> Asset:
    """Return an Asset with sensible defaults, accepting overrides."""
    defaults = {
        "name": "default-asset",
        "asset_type": AssetType.VM,
        "platform": Platform.VSPHERE,
        "status": AssetStatus.RUNNING,
    }
    defaults.update(overrides)
    return Asset(**defaults)


def _seed_two_platforms(db_session) -> list[Asset]:
    """Seed assets across vSphere and OPENSTACK platforms."""
    assets = [
        Asset(name="vs-vm-1", asset_type=AssetType.VM, platform=Platform.VSPHERE,
              status=AssetStatus.RUNNING, ip_address="10.0.1.1"),
        Asset(name="vs-vm-2", asset_type=AssetType.VM, platform=Platform.VSPHERE,
              status=AssetStatus.STOPPED, ip_address="10.0.1.2"),
        Asset(name="vs-host-1", asset_type=AssetType.HOST, platform=Platform.VSPHERE,
              status=AssetStatus.RUNNING, ip_address="10.0.1.10"),
        Asset(name="kvm-vm-1", asset_type=AssetType.VM, platform=Platform.OPENSTACK,
              status=AssetStatus.RUNNING, ip_address="10.0.2.1"),
        Asset(name="kvm-vm-2", asset_type=AssetType.VM, platform=Platform.OPENSTACK,
              status=AssetStatus.ERROR, ip_address="10.0.2.2"),
        Asset(name="kvm-storage-1", asset_type=AssetType.STORAGE, platform=Platform.OPENSTACK,
              status=AssetStatus.MAINTENANCE, ip_address="10.0.2.100"),
    ]
    for a in assets:
        db_session.add(a)
    return assets


# ---------------------------------------------------------------------------
# Cross-platform listing
# ---------------------------------------------------------------------------
class TestCrossPlatformResourceListing:
    """E2E: listing resources returns assets from all platforms."""

    @pytest.mark.asyncio
    async def test_cross_platform_resource_listing(self, db_session):
        """Seeding vSphere + KVM assets and calling list_resources() returns all of them."""
        from app.services.v2.resource_service import ResourceService

        seeded = _seed_two_platforms(db_session)
        await db_session.flush()

        service = ResourceService(db_session)
        result = await service.list_resources()

        assert result["total"] == 6
        assert len(result["items"]) == 6

        names = {item.name for item in result["items"]}
        expected = {a.name for a in seeded}
        assert names == expected


# ---------------------------------------------------------------------------
# Filter chain
# ---------------------------------------------------------------------------
class TestResourceFilteringChain:
    """E2E: applying multiple filters in sequence narrows results correctly."""

    @pytest.mark.asyncio
    async def test_resource_filtering_chain(self, db_session):
        """Filter by asset_type=vm, then status=running, then search by name."""
        from app.services.v2.resource_service import ResourceService

        _seed_two_platforms(db_session)
        await db_session.flush()

        service = ResourceService(db_session)

        # Step 1: filter by type=vm → 4 VMs
        r1 = await service.list_resources(filters={"asset_type": "vm"})
        assert r1["total"] == 4
        for item in r1["items"]:
            assert item.asset_type == AssetType.VM

        # Step 2: filter by type=vm AND status=running → vs-vm-1, kvm-vm-1
        r2 = await service.list_resources(filters={"asset_type": "vm", "status": "running"})
        assert r2["total"] == 2
        names_r2 = {item.name for item in r2["items"]}
        assert names_r2 == {"vs-vm-1", "kvm-vm-1"}

        # Step 3: filter by type=vm AND status=running AND search="vs" → vs-vm-1 only
        r3 = await service.list_resources(filters={"asset_type": "vm", "status": "running", "search": "vs"})
        assert r3["total"] == 1
        assert r3["items"][0].name == "vs-vm-1"


# ---------------------------------------------------------------------------
# Pagination consistency
# ---------------------------------------------------------------------------
class TestPaginationConsistency:
    """E2E: page 1 + page 2 items = total with no overlap."""

    @pytest.mark.asyncio
    async def test_pagination_consistency(self, db_session):
        """Summing items across all pages equals total, with no duplicate IDs."""
        from app.services.v2.resource_service import ResourceService

        # Seed 7 assets so we get 3 pages with page_size=3
        assets = [
            _make_asset(name=f"vm-{i}", platform=Platform.VSPHERE, status=AssetStatus.RUNNING)
            for i in range(7)
        ]
        for a in assets:
            db_session.add(a)
        await db_session.flush()

        service = ResourceService(db_session)
        page_size = 3

        page1 = await service.list_resources(page=1, page_size=page_size)
        page2 = await service.list_resources(page=2, page_size=page_size)
        page3 = await service.list_resources(page=3, page_size=page_size)

        # Total matches
        assert page1["total"] == 7
        assert page2["total"] == 7
        assert page3["total"] == 7

        # Page sizes
        assert len(page1["items"]) == 3
        assert len(page2["items"]) == 3
        assert len(page3["items"]) == 1

        # No overlap between pages
        ids1 = {item.id for item in page1["items"]}
        ids2 = {item.id for item in page2["items"]}
        ids3 = {item.id for item in page3["items"]}
        assert ids1.isdisjoint(ids2)
        assert ids1.isdisjoint(ids3)
        assert ids2.isdisjoint(ids3)

        # Union covers all 7
        all_ids = ids1 | ids2 | ids3
        assert len(all_ids) == 7
