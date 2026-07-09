"""V2 Resource API endpoints — unified cross-platform asset query.

Provides a read-only aggregation layer over assets that may originate
from heterogeneous infrastructure platforms (vSphere, KVM, etc.).

All endpoints use the new V2 service layer from app.services.v2.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.asset import Asset, AssetStatus, AssetType, Platform

router = APIRouter(prefix="/resources", tags=["Resources V2"])

# ---------------------------------------------------------------------------
# Pydantic schemas
# ---------------------------------------------------------------------------


class ResourceItem(BaseModel):
    """A single resource (asset) in the unified list."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    asset_type: str
    platform: str
    status: str
    ip_address: str | None = None
    hostname: str | None = None
    location: str | None = None
    environment: str | None = None
    tags: dict[str, Any] | None = None
    metadata_: dict[str, Any] | None = Field(None, alias="metadata_")
    created_at: str | None = None
    updated_at: str | None = None


class ResourceListResponse(BaseModel):
    """Paginated list of resources in a consistent wrapper."""

    items: list[ResourceItem]
    total: int
    page: int
    pages: int
    page_size: int


class ResourceStats(BaseModel):
    """Aggregated resource statistics across all platforms."""

    total_resources: int
    by_type: list[dict[str, Any]]
    by_status: list[dict[str, Any]]
    by_platform: list[dict[str, Any]]
    generated_at: str


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------


@router.get("", response_model=ResourceListResponse, summary="List resources")
async def list_resources(
    platform_id: int | None = Query(None, description="Filter by originating platform ID"),
    asset_type: str | None = Query(None, description="Filter by asset type (vm, host, storage, …)"),
    status: str | None = Query(None, description="Filter by status (running, stopped, error, …)"),
    search: str | None = Query(None, description="Free-text search on name / hostname"),
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(50, ge=1, le=200, description="Items per page"),
    session: AsyncSession = Depends(get_db),
) -> ResourceListResponse:
    """Return a paginated, filterable list of cross-platform resources.

    Response uses the consistent ``{items, total, page, pages, page_size}``
    format shared across all V2 endpoints.
    """
    stmt = select(Asset)
    count_stmt = select(func.count()).select_from(Asset)

    # Platform filter: translate platform_id → Platform enum value
    if platform_id is not None:
        from app.models.platform import PlatformRecord

        platform_record = await session.get(PlatformRecord, platform_id)
        if platform_record is not None:
            # Try enum match first, fall back to case-insensitive raw match
            matched = False
            for p in Platform:
                if p.value.lower() == platform_record.platform_type.lower():
                    stmt = stmt.where(Asset.platform == p)
                    count_stmt = count_stmt.where(Asset.platform == p)
                    matched = True
                    break
            if not matched:
                stmt = stmt.where(Asset.platform == platform_record.platform_type)
                count_stmt = count_stmt.where(Asset.platform == platform_record.platform_type)

    if asset_type is not None:
        try:
            at_enum = AssetType(asset_type)
            stmt = stmt.where(Asset.asset_type == at_enum)
            count_stmt = count_stmt.where(Asset.asset_type == at_enum)
        except ValueError:
            pass  # ignore invalid type values

    if status is not None:
        try:
            st_enum = AssetStatus(status)
            stmt = stmt.where(Asset.status == st_enum)
            count_stmt = count_stmt.where(Asset.status == st_enum)
        except ValueError:
            pass

    if search:
        pattern = f"%{search}%"
        search_filter = Asset.name.ilike(pattern) | Asset.hostname.ilike(pattern)
        stmt = stmt.where(search_filter)
        count_stmt = count_stmt.where(search_filter)

    # Total count
    total_result = await session.execute(count_stmt)
    total = total_result.scalar_one()

    # Page query
    stmt = stmt.order_by(Asset.id.desc()).offset((page - 1) * page_size).limit(page_size)
    result = await session.execute(stmt)
    items = list(result.scalars().all())

    pages = (total + page_size - 1) // page_size if total > 0 else 0

    return ResourceListResponse(
        items=[_to_resource_item(a) for a in items],
        total=total,
        page=page,
        pages=pages,
        page_size=page_size,
    )


@router.get("/stats", response_model=ResourceStats, summary="Resource statistics")
async def get_resource_stats(
    session: AsyncSession = Depends(get_db),
) -> ResourceStats:
    """Return aggregated resource counts grouped by type, status, and platform."""
    total_r = await session.execute(select(func.count()).select_from(Asset))
    total = total_r.scalar_one()

    # By type
    by_type_raw = await session.execute(
        select(Asset.asset_type, func.count().label("count")).group_by(Asset.asset_type)
    )
    by_type = [{"asset_type": row[0].value, "count": row[1]} for row in by_type_raw.all()]

    # By status
    by_status_raw = await session.execute(
        select(Asset.status, func.count().label("count")).group_by(Asset.status)
    )
    by_status = [{"status": row[0].value, "count": row[1]} for row in by_status_raw.all()]

    # By platform
    by_platform_raw = await session.execute(
        select(Asset.platform, func.count().label("count")).group_by(Asset.platform)
    )
    by_platform = [{"platform": row[0].value, "count": row[1]} for row in by_platform_raw.all()]

    return ResourceStats(
        total_resources=total,
        by_type=by_type,
        by_status=by_status,
        by_platform=by_platform,
        generated_at=datetime.now(timezone.utc).isoformat(),
    )


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _to_resource_item(asset: Asset) -> ResourceItem:
    """Convert an Asset ORM object to a ResourceItem schema."""
    return ResourceItem(
        id=asset.id,
        name=asset.name,
        asset_type=asset.asset_type.value if hasattr(asset.asset_type, "value") else str(asset.asset_type),
        platform=asset.platform.value if hasattr(asset.platform, "value") else str(asset.platform),
        status=asset.status.value if hasattr(asset.status, "value") else str(asset.status),
        ip_address=asset.ip_address,
        hostname=asset.hostname,
        location=asset.location,
        environment=asset.environment,
        tags=asset.tags,
        metadata_=asset.metadata_,
        created_at=asset.created_at.isoformat() if asset.created_at else None,
        updated_at=asset.updated_at.isoformat() if asset.updated_at else None,
    )
