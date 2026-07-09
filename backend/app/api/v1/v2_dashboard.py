"""V2 Dashboard API endpoints — cross-platform observability aggregation.

Provides high-level overview data, trend predictions, and a record of
recent operations across all connected infrastructure platforms.

All endpoints use the new V2 service layer from app.services.v2.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.alert import Alert
from app.models.asset import Asset
from app.models.operation import Operation, OperationStatus

router = APIRouter(prefix="/dashboard", tags=["Dashboard V2"])

# ---------------------------------------------------------------------------
# Pydantic schemas
# ---------------------------------------------------------------------------


class DashboardOverview(BaseModel):
    """Cross-platform infrastructure overview."""

    total_platforms: int
    connected_platforms: int
    total_assets: int
    running_assets: int
    stopped_assets: int
    assets_by_type: list[dict[str, Any]]
    active_alerts: int
    alerts_by_severity: list[dict[str, Any]]
    pending_operations: int
    completed_operations_24h: int
    generated_at: str


class TrendPoint(BaseModel):
    """A single point in a forecast series."""

    date: str
    value: float
    predicted: bool = False


class ForecastSeries(BaseModel):
    """A named forecast series."""

    name: str
    unit: str
    forecast: list[TrendPoint] = []


class TrendPrediction(BaseModel):
    """30-day trend forecast response."""

    horizon_days: int = 30
    series: list[ForecastSeries] = []
    generated_at: str


class RecentOperationItem(BaseModel):
    """A single recent operation entry."""

    id: int
    title: str
    status: str
    created_at: str
    created_by: str | None = None


class RecentOperationsResponse(BaseModel):
    """List of recent operations."""

    items: list[RecentOperationItem]
    total: int


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------


@router.get("/overview", response_model=DashboardOverview, summary="Dashboard overview")
async def get_dashboard_overview(
    session: AsyncSession = Depends(get_db),
) -> DashboardOverview:
    """Return a cross-platform infrastructure overview."""
    from app.models.platform import PlatformRecord

    # Platform counts
    platform_count_r = await session.execute(select(func.count()).select_from(PlatformRecord))
    total_platforms = platform_count_r.scalar_one()

    connected_r = await session.execute(
        select(func.count()).select_from(PlatformRecord).where(PlatformRecord.connected.is_(True))
    )
    connected_platforms = connected_r.scalar_one()

    # Asset counts
    asset_count_r = await session.execute(select(func.count()).select_from(Asset))
    total_assets = asset_count_r.scalar_one()

    running_r = await session.execute(
        select(func.count()).select_from(Asset).where(Asset.status == "running")
    )
    running_assets = running_r.scalar_one()

    stopped_r = await session.execute(
        select(func.count()).select_from(Asset).where(Asset.status == "stopped")
    )
    stopped_assets = stopped_r.scalar_one()

    # Assets by type
    by_type_raw = await session.execute(
        select(Asset.asset_type, func.count().label("count")).group_by(Asset.asset_type)
    )
    assets_by_type = [{"asset_type": r[0].value, "count": r[1]} for r in by_type_raw.all()]

    # Active alerts
    active_alerts_r = await session.execute(
        select(func.count()).select_from(Alert).where(Alert.status == "active")
    )
    active_alerts = active_alerts_r.scalar_one()

    # Alerts by severity
    by_severity_raw = await session.execute(
        select(Alert.severity, func.count().label("count")).group_by(Alert.severity)
    )
    alerts_by_severity = [{"severity": r[0].value, "count": r[1]} for r in by_severity_raw.all()]

    # Pending operations
    pending_r = await session.execute(
        select(func.count())
        .select_from(Operation)
        .where(Operation.status == OperationStatus.PENDING)
    )
    pending_operations = pending_r.scalar_one()

    # Completed operations in last 24 h
    cutoff = datetime.now(timezone.utc) - timedelta(hours=24)
    completed_24h_r = await session.execute(
        select(func.count())
        .select_from(Operation)
        .where(Operation.status == OperationStatus.COMPLETED)
        .where(Operation.completed_at >= cutoff)
    )
    completed_operations_24h = completed_24h_r.scalar_one()

    return DashboardOverview(
        total_platforms=total_platforms,
        connected_platforms=connected_platforms,
        total_assets=total_assets,
        running_assets=running_assets,
        stopped_assets=stopped_assets,
        assets_by_type=assets_by_type,
        active_alerts=active_alerts,
        alerts_by_severity=alerts_by_severity,
        pending_operations=pending_operations,
        completed_operations_24h=completed_operations_24h,
        generated_at=datetime.now(timezone.utc).isoformat(),
    )


@router.get(
    "/trend-prediction",
    response_model=TrendPrediction,
    summary="Trend prediction (30-day forecast)",
)
async def get_trend_predictions(
    session: AsyncSession = Depends(get_db),
) -> TrendPrediction:
    """Return a 30-day trend forecast for key infrastructure metrics.

    Currently uses a linear projection from recent historical data.
    In v3.4+, this will integrate with a proper time-series model.
    """
    now = datetime.now(timezone.utc)
    horizon_days = 30

    # Historical alert counts (last 14 days)
    history_start = now - timedelta(days=14)
    alert_history_r = await session.execute(
        select(Alert.created_at).where(Alert.created_at >= history_start)
    )
    daily_alert_counts: dict[str, int] = {}
    for (created_at,) in alert_history_r.all():
        if created_at is None:
            continue
        day_key = created_at.date().isoformat()
        daily_alert_counts[day_key] = daily_alert_counts.get(day_key, 0) + 1

    # Build historical + forecast series
    alert_series_forecast: list[TrendPoint] = []
    for i in range(horizon_days):
        date = (now + timedelta(days=i)).date()
        date_str = date.isoformat()
        is_future = i >= 14  # Next 16 days are forecast
        if is_future:
            # Simple projection: average of historical data
            avg = sum(daily_alert_counts.values()) / max(len(daily_alert_counts), 1)
            value = round(avg, 1)
        else:
            value = float(daily_alert_counts.get(date_str, 0))
        alert_series_forecast.append(TrendPoint(date=date_str, value=value, predicted=is_future))

    # Asset growth forecast (simple linear trend from current count)
    asset_count_r = await session.execute(select(func.count()).select_from(Asset))
    current_asset_count = asset_count_r.scalar_one()
    # Assume ~2% daily growth rate for demonstration
    asset_series_forecast: list[TrendPoint] = []
    for i in range(horizon_days):
        date = (now + timedelta(days=i)).date()
        date_str = date.isoformat()
        is_future = i >= 7
        if is_future:
            projected = current_asset_count * (1.02 ** (i - 6))
            value = round(projected)
        else:
            value = float(current_asset_count)
        asset_series_forecast.append(TrendPoint(date=date_str, value=value, predicted=is_future))

    return TrendPrediction(
        horizon_days=horizon_days,
        series=[
            ForecastSeries(name="Alert Forecast", unit="count", forecast=alert_series_forecast),
            ForecastSeries(
                name="Asset Growth Forecast", unit="count", forecast=asset_series_forecast
            ),
        ],
        generated_at=now.isoformat(),
    )


@router.get(
    "/recent-operations",
    response_model=RecentOperationsResponse,
    summary="Recent operations",
)
async def get_recent_operations(
    limit: int = Query(10, ge=1, le=100, description="Maximum number of items to return"),
    session: AsyncSession = Depends(get_db),
) -> RecentOperationsResponse:
    """Return the most recently created operations."""
    stmt = select(Operation).order_by(Operation.id.desc()).limit(limit)
    result = await session.execute(stmt)
    operations = list(result.scalars().all())

    return RecentOperationsResponse(
        items=[
            RecentOperationItem(
                id=op.id,
                title=op.title,
                status=op.status.value if hasattr(op.status, "value") else str(op.status),
                created_at=op.created_at.isoformat() if op.created_at else "",
                created_by=op.created_by,
            )
            for op in operations
        ],
        total=len(operations),
    )
