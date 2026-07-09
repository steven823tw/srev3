"""SREv4 Dashboard aggregation service.

Provides cross-platform overview, trend predictions, recent operations,
and platform health cards.
"""
from __future__ import annotations

from types import SimpleNamespace

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.alert import Alert, AlertSeverity, AlertStatus
from app.models.asset import Asset, AssetStatus, AssetType
from app.models.operation import Operation, OperationStatus
from app.models.platform import PlatformRecord


class DashboardService:
    """SREv4 仪表盘聚合服务."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_overview(self) -> SimpleNamespace:
        """GET /api/v1/dashboard/overview — 跨平台概览.

        Returns aggregated counts and breakdowns for assets, alerts,
        and recent operations as a SimpleNamespace.
        """
        # total_assets — count ALL asset types (not just VM+HOST)
        total_assets_stmt = select(func.count()).select_from(Asset)
        total_assets_result = await self._session.execute(total_assets_stmt)
        total_assets = total_assets_result.scalar_one()

        # active_alerts — count alerts WHERE status='active'
        active_alert_stmt = (
            select(func.count())
            .select_from(Alert)
            .where(Alert.status == AlertStatus.ACTIVE)
        )
        active_alert_result = await self._session.execute(active_alert_stmt)
        active_alerts = active_alert_result.scalar_one()

        # critical_alerts — severity IN ('critical', 'P0', 'P1')
        # 'critical' is a string literal; P0/P1 are the actual enum values
        critical_stmt = (
            select(func.count())
            .select_from(Alert)
            .where(
                Alert.severity.in_([
                    AlertSeverity.P0,
                    AlertSeverity.P1,
                ])
            )
        )
        critical_result = await self._session.execute(critical_stmt)
        critical_alerts = critical_result.scalar_one()

        # assets_by_type — GROUP BY asset_type
        assets_by_type_stmt = (
            select(Asset.asset_type, func.count())
            .group_by(Asset.asset_type)
        )
        assets_by_type_result = await self._session.execute(assets_by_type_stmt)
        assets_by_type = [
            SimpleNamespace(asset_type=row[0].value if hasattr(row[0], 'value') else row[0], count=row[1])
            for row in assets_by_type_result.all()
        ]

        # assets_by_status — GROUP BY status
        assets_by_status_stmt = (
            select(Asset.status, func.count())
            .group_by(Asset.status)
        )
        assets_by_status_result = await self._session.execute(assets_by_status_stmt)
        assets_by_status = [
            SimpleNamespace(status=row[0].value if hasattr(row[0], 'value') else row[0], count=row[1])
            for row in assets_by_status_result.all()
        ]

        # alerts_by_severity — GROUP BY severity
        alerts_by_severity_stmt = (
            select(Alert.severity, func.count())
            .group_by(Alert.severity)
        )
        alerts_by_severity_result = await self._session.execute(alerts_by_severity_stmt)
        alerts_by_severity = [
            SimpleNamespace(severity=row[0].value if hasattr(row[0], 'value') else row[0], count=row[1])
            for row in alerts_by_severity_result.all()
        ]

        # operations_pending_approval — count WHERE status='pending'
        pending_stmt = (
            select(func.count())
            .select_from(Operation)
            .where(Operation.status == OperationStatus.PENDING)
        )
        pending_result = await self._session.execute(pending_stmt)
        operations_pending_approval = pending_result.scalar_one()

        # recent_operations
        recent_operations = await self.get_recent_operations(limit=10)

        return SimpleNamespace(
            total_assets=total_assets,
            active_alerts=active_alerts,
            critical_alerts=critical_alerts,
            assets_by_type=assets_by_type,
            assets_by_status=assets_by_status,
            alerts_by_severity=alerts_by_severity,
            operations_pending_approval=operations_pending_approval,
            recent_operations=recent_operations,
        )

    async def get_trend_predictions(self) -> list[dict]:
        """GET /api/v1/dashboard/trend-prediction — 趋势预测.

        Placeholder for P2 TrendEngine integration.
        Returns empty list for now; will be replaced with real predictions
        once TrendEngine is wired in Sprint 2 P2.
        """
        return []

    async def get_recent_operations(self, limit: int = 10) -> list[dict]:
        """GET /api/v1/dashboard/recent-operations — 最近操作.

        Returns the most recent operations joined with platform and asset names.
        """
        stmt = (
            select(Operation)
            .order_by(Operation.created_at.desc())
            .limit(limit)
        )
        result = await self._session.execute(stmt)
        operations = result.scalars().all()

        # Collect asset IDs for batch lookup
        asset_ids = {op.asset_id for op in operations if op.asset_id is not None}
        asset_map: dict[int, Asset] = {}
        if asset_ids:
            asset_stmt = select(Asset).where(Asset.id.in_(asset_ids))
            asset_result = await self._session.execute(asset_stmt)
            for asset in asset_result.scalars().all():
                asset_map[asset.id] = asset

        items: list[dict] = []
        for op in operations:
            asset = asset_map.get(op.asset_id) if op.asset_id else None

            # Derive platform name from asset if available
            platform_name = None
            if asset and asset.platform:
                platform_stmt = select(PlatformRecord).where(
                    PlatformRecord.platform_type == asset.platform.value
                ).limit(1)
                platform_result = await self._session.execute(platform_stmt)
                platform_record = platform_result.scalars().first()
                if platform_record:
                    platform_name = platform_record.name

            items.append({
                "id": op.id,
                "title": op.title,
                "status": op.status.value if op.status else None,
                "asset_id": op.asset_id,
                "asset_name": asset.name if asset else None,
                "platform_name": platform_name,
                "created_by": op.created_by,
                "created_at": op.created_at.isoformat() if op.created_at else None,
                "completed_at": op.completed_at.isoformat() if op.completed_at else None,
            })

        return items

    async def get_platform_health(self) -> list[dict]:
        """平台健康状态卡片.

        Returns per-platform health info including vm_count, host_count,
        connection status, health check timestamp, and status label.
        """
        stmt = select(PlatformRecord).order_by(PlatformRecord.name)
        result = await self._session.execute(stmt)
        platforms = result.scalars().all()

        items: list[dict] = []
        for p in platforms:
            # Count VMs for this platform via asset.platform enum match
            vm_count_stmt = (
                select(func.count())
                .select_from(Asset)
                .where(Asset.asset_type == AssetType.VM)
                .where(Asset.platform == p.platform_type)
            )
            vm_count_result = await self._session.execute(vm_count_stmt)
            vm_count = vm_count_result.scalar_one()

            # Count hosts for this platform
            host_count_stmt = (
                select(func.count())
                .select_from(Asset)
                .where(Asset.asset_type == AssetType.HOST)
                .where(Asset.platform == p.platform_type)
            )
            host_count_result = await self._session.execute(host_count_stmt)
            host_count = host_count_result.scalar_one()

            health_status = p.health_status if hasattr(p, "health_status") else None

            items.append({
                "id": p.id,
                "name": p.name,
                "platform_type": p.platform_type,
                "connected": p.connected,
                "vm_count": vm_count,
                "host_count": host_count,
                "health_status": health_status,
                "status": health_status,
                "health_checked_at": (
                    p.health_checked_at.isoformat()
                    if hasattr(p, "health_checked_at") and p.health_checked_at
                    else None
                ),
            })

        return items
