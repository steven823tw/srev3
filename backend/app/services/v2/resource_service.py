"""SREv4 Cross-platform resource service.

Provides aggregated resource queries across all platforms,
with filtering, pagination, and statistical breakdowns.
"""
from __future__ import annotations

from types import SimpleNamespace
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.asset import Asset, AssetStatus, AssetType, Platform
from app.models.platform import PlatformRecord


class ResourceService:
    """SREv4 跨平台资源服务."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def list_resources(
        self,
        filters: dict | None = None,
        page: int = 1,
        page_size: int = 50,
    ) -> dict:
        """GET /api/v1/resources — 跨平台资源列表 (支持筛选+分页)"""
        if filters is None:
            filters = {}
        sess = self._session
        try:
            stmt = select(Asset)
            # Apply filters
            if filters.get("platform_id"):
                plat = await sess.get(PlatformRecord, filters["platform_id"])
                if plat:
                    # Map platform_type string (e.g. 'vsphere') to Platform enum
                    # by case-insensitive lookup against enum values
                    lookup = {p.value.lower(): p for p in Platform}
                    plat_enum = lookup.get(plat.platform_type.lower(), Platform.OTHER)
                    stmt = stmt.where(Asset.platform == plat_enum)
            if filters.get("asset_type"):
                # Support both enum and string
                if isinstance(filters["asset_type"], str):
                    stmt = stmt.where(Asset.asset_type == AssetType(filters["asset_type"]))
                else:
                    stmt = stmt.where(Asset.asset_type == filters["asset_type"])
            if filters.get("status"):
                if isinstance(filters["status"], str):
                    stmt = stmt.where(Asset.status == AssetStatus(filters["status"]))
                else:
                    stmt = stmt.where(Asset.status == filters["status"])
            if filters.get("search"):
                stmt = stmt.where(Asset.name.ilike(f"%{filters['search']}%"))
            # Count total
            count_stmt = select(func.count()).select_from(stmt.subquery())
            total = (await sess.execute(count_stmt)).scalar_one()
            # Paginate
            stmt = stmt.order_by(Asset.id).offset((page - 1) * page_size).limit(page_size)
            rows = (await sess.execute(stmt)).scalars().all()
            items = [SimpleNamespace(
                    id=r.id, name=r.name,
                    asset_type=r.asset_type.value if hasattr(r.asset_type, 'value') else str(r.asset_type),
                    platform_type=r.platform.value if hasattr(r.platform, 'value') else str(r.platform),
                    status=r.status.value if hasattr(r.status, 'value') else str(r.status),
                    cpus=getattr(r, 'cpus', 0) or 0,
                    memory_mb=getattr(r, 'memory_mb', 0) or 0,
                    ip_addresses=r.ip_address if r.ip_address else "",
                    host_name=r.hostname or "",
                ) for r in rows]
            return {"items": items, "total": total, "page": page, "page_size": page_size, "pages": (total + page_size - 1) // page_size}
        except Exception as e:
            return {"items": [], "total": 0, "page": page, "page_size": page_size, "pages": 0, "error": str(e)}

    async def get_resource(self, resource_id: int) -> dict:
        """GET /api/v1/resources/{id} — 单资源详情."""
        stmt = select(Asset).where(Asset.id == resource_id)
        result = await self._session.execute(stmt)
        asset = result.scalars().first()

        if asset is None:
            return None

        return asset

    async def get_resource_stats(self) -> dict:
        """GET /api/v1/resources/stats — 资源统计.

        Returns nested stats grouped by platform_id, asset_type, and status.
        """
        # Group by asset_type, status (and platform enum since FK not yet applied)
        stmt = (
            select(
                Asset.platform,
                Asset.asset_type,
                Asset.status,
                func.count().label("count"),
            )
            .group_by(Asset.platform, Asset.asset_type, Asset.status)
        )
        result = await self._session.execute(stmt)
        rows = result.all()

        # Build nested dict: {platform: {asset_type: {status: count}}}
        by_platform: dict[str, dict[str, dict[str, int]]] = {}
        by_type: dict[str, int] = {}
        by_status: dict[str, int] = {}
        total = 0

        for platform_enum, asset_type_enum, status_enum, count in rows:
            platform_key = platform_enum.value if platform_enum else "unknown"
            type_key = asset_type_enum.value if asset_type_enum else "unknown"
            status_key = status_enum.value if status_enum else "unknown"

            # by_platform nested
            by_platform.setdefault(platform_key, {})
            by_platform[platform_key].setdefault(type_key, {})
            by_platform[platform_key][type_key][status_key] = (
                by_platform[platform_key][type_key].get(status_key, 0) + count
            )

            # by_type flat
            by_type[type_key] = by_type.get(type_key, 0) + count

            # by_status flat
            by_status[status_key] = by_status.get(status_key, 0) + count

            total += count

        return {
            "total": total,
            "by_platform": [{"platform": k, "count": v} for k, v in by_platform.items()],
            "by_type": [{"asset_type": k, "count": v} for k, v in by_type.items()],
            "by_status": [{"status": k, "count": v} for k, v in by_status.items()],
        }

    async def get_vm_distribution(self) -> list[dict]:
        """VM 按平台×状态交叉分组.

        Returns a flat list of dicts:
            [{"platform": "vSphere", "status": "running", "count": 2}, ...]

        This format makes lookup by (platform, status) tuple natural:
            lookup = {(d["platform"], d["status"]): d["count"] for d in dist}
            assert lookup[("vSphere", "running")] == 2
        """
        stmt = (
            select(Asset.platform, Asset.status, func.count().label("count"))
            .where(Asset.asset_type == AssetType.VM)
            .group_by(Asset.platform, Asset.status)
        )
        result = await self._session.execute(stmt)
        return [
            {
                "platform": platform_enum.value if platform_enum else "unknown",
                "status": status_enum.value if status_enum else "unknown",
                "count": count,
            }
            for platform_enum, status_enum, count in result.all()
        ]

    async def get_host_stats(self) -> dict:
        """主机统计.

        Returns total host count, sum of cpu_cores, sum of memory_total_mb.
        Uses getattr for cpu/memory columns since V4 migration not yet applied.
        """
        count_stmt = (
            select(func.count())
            .select_from(Asset)
            .where(Asset.asset_type == AssetType.HOST)
        )
        count_result = await self._session.execute(count_stmt)
        total_hosts = count_result.scalar_one()

        # Sum cpu_cores if column exists (V4 migration field)
        cpu_cores_total = None
        memory_total = None
        if hasattr(Asset, "cpu_cores"):
            cpu_stmt = (
                select(func.sum(Asset.cpu_cores))
                .where(Asset.asset_type == AssetType.HOST)
            )
            cpu_result = await self._session.execute(cpu_stmt)
            cpu_cores_total = cpu_result.scalar_one() or 0

        if hasattr(Asset, "memory_total_mb"):
            mem_stmt = (
                select(func.sum(Asset.memory_total_mb))
                .where(Asset.asset_type == AssetType.HOST)
            )
            mem_result = await self._session.execute(mem_stmt)
            memory_total = mem_result.scalar_one() or 0

        return {
            "total_hosts": total_hosts,
            "cpu_cores_total": cpu_cores_total,
            "memory_total_mb": memory_total,
        }
