"""V2 Inspection API endpoints — SREv4 巡检接口.

Provides RESTful endpoints for:
- Triggering inspection runs (multi-platform)
- Querying run results and check results
- Health score aggregation with per-platform breakdown
- Trend analysis over configurable time windows
- Remediation ticket management

All endpoints are async and use the InspectionService from
app.services.v2.inspection_service.
"""
from __future__ import annotations

import os
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.dependencies import CurrentUser
from app.exceptions import NotFoundException
from app.models.check_result import CheckResult
from app.models.check_unit import CheckUnit
from app.models.inspection_run import InspectionRun
from app.models.remediation_ticket import RemediationTicket
from app.services.v2.inspection_service import InspectionService

router = APIRouter(prefix="/inspection", tags=["Inspection V2"])

# Module-level service instance
_inspection_service = InspectionService()


def get_inspection_service() -> InspectionService:
    """Return the module-level InspectionService singleton."""
    return _inspection_service


# ---------------------------------------------------------------------------
# Pydantic request schemas
# ---------------------------------------------------------------------------


class InspectionRunRequestV2(BaseModel):
    """Request body to trigger an inspection run.

    Supports multi-platform and category filtering.
    """

    platforms: list[str] | None = Field(
        default=None,
        description=(
            "Platform identifiers to inspect. "
            "Supported: vsphere, fusioncompute, cnware, openstack, linux, windows. "
            "If None, inspects all platforms with registered assets."
        ),
    )
    categories: list[str] | None = Field(
        default=None,
        description="Check categories to include (e.g. cpu, memory, storage, security).",
    )
    scope: str = Field(
        default="all",
        description="Scope of inspection: 'all' or a specific platform identifier.",
    )


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------


@router.post(
    "/run",
    summary="触发巡检",
    description="触发一次多平台巡检，返回巡检运行摘要。",
)
async def run_inspection(
    request: InspectionRunRequestV2,
    user: CurrentUser,
    session: Annotated[AsyncSession, Depends(get_db)],
    service: InspectionService = Depends(get_inspection_service),
) -> dict[str, Any]:
    """触发巡检.

    Executes the full inspection pipeline:
    load check units → discover targets → collect → analyze →
    risk assess → generate tickets → auto-remediate → calculate health score.
    """
    result = await service.run_inspection(
        session=session,
        platforms=request.platforms,
        categories=request.categories,
        scope=request.scope,
    )

    return {
        "id": result["run_id"],
        "trigger": "manual",
        "platform": request.scope if request.scope != "all" else None,
        "status": result["status"],
        "total_checks": result["total"],
        "passed": result["passed"],
        "warnings": result["warnings"],
        "criticals": result["criticals"],
        "errors": result["errors"],
        "tickets_created": result["tickets_created"],
        "health_score": result["health_score"],
        "started_at": result["started_at"],
        "finished_at": result["finished_at"],
        "created_at": result["started_at"],
    }


@router.get(
    "/runs/{run_id}",
    summary="获取运行详情",
    responses={404: {"description": "Run not found"}},
)
async def get_run_detail(
    run_id: str,
    session: Annotated[AsyncSession, Depends(get_db)],
    service: InspectionService = Depends(get_inspection_service),
) -> dict[str, Any]:
    """获取运行详情.

    Returns the full inspection run with all check results included.
    """
    return await service.get_run_results(session, run_id)


@router.get(
    "/results",
    summary="获取检查结果列表",
    description="获取检查结果列表，支持分页和多种过滤条件。",
)
async def get_results(
    session: Annotated[AsyncSession, Depends(get_db)],
    run_id: str | None = None,
    latest: bool = Query(default=False, description="Only return results from the latest run"),
    platform: str | None = None,
    status: str | None = None,
    page: int = Query(default=1, ge=1, description="Page number (1-indexed)"),
    page_size: int = Query(default=50, ge=1, le=200, description="Items per page"),
) -> dict[str, Any]:
    """获取检查结果列表 (paginated).

    Supports filtering by run_id, latest run, platform, and status.
    """
    # If latest=true, find the latest run_id
    if latest and not run_id:
        from app.models.inspection_run import InspectionRun
        latest_run_stmt = select(InspectionRun.id).order_by(InspectionRun.created_at.desc()).limit(1)
        latest_run_result = await session.execute(latest_run_stmt)
        run_id = latest_run_result.scalar_one_or_none()

    stmt = select(CheckResult).order_by(CheckResult.created_at.desc())
    count_stmt = select(func.count()).select_from(CheckResult)

    if run_id:
        stmt = stmt.where(CheckResult.run_id == run_id)
        count_stmt = count_stmt.where(CheckResult.run_id == run_id)
    if status:
        stmt = stmt.where(CheckResult.status == status)
        count_stmt = count_stmt.where(CheckResult.status == status)
    if platform:
        # Join with check_units to filter by platform
        stmt = stmt.join(CheckUnit, CheckResult.check_unit_id == CheckUnit.id)
        stmt = stmt.where(CheckUnit.platform == platform)

    # Pagination
    offset = (page - 1) * page_size
    stmt = stmt.limit(page_size).offset(offset)

    result = await session.execute(stmt)
    items = list(result.scalars().all())

    # Total count
    total_result = await session.execute(count_stmt)
    total = total_result.scalar() or 0

    return {
        "items": [_serialize_check_result(r) for r in items],
        "total": total,
        "page": page,
        "page_size": page_size,
    }


@router.get(
    "/check-units",
    summary="获取检查项列表",
    description="获取所有已注册的检查项，支持平台和类别过滤。",
)
async def get_check_units(
    session: Annotated[AsyncSession, Depends(get_db)],
    platform: str | None = None,
    category: str | None = None,
    service: InspectionService = Depends(get_inspection_service),
) -> list[dict[str, Any]]:
    """获取检查项列表."""
    return await service.get_check_units(session, platform=platform, category=category)


@router.get(
    "/health/score",
    summary="获取健康评分",
    description="获取最新巡检运行的健康评分，包含各平台分解。",
)
async def get_health_score(
    session: Annotated[AsyncSession, Depends(get_db)],
    service: InspectionService = Depends(get_inspection_service),
) -> dict[str, Any]:
    """获取健康评分."""
    return await service.get_health_score(session)


@router.get(
    "/trends",
    summary="趋势分析",
    description="获取指定指标在时间窗口内的趋势数据。",
)
async def get_trends(
    session: Annotated[AsyncSession, Depends(get_db)],
    metric: str = Query(default="health_score", description="指标名称 (e.g. cpu_usage, health_score)"),
    days: int = Query(default=30, ge=1, le=365, description="查询天数"),
    service: InspectionService = Depends(get_inspection_service),
) -> list[dict[str, Any]]:
    """趋势分析."""
    return await service.get_trend_analysis(session, metric=metric, days=days)


@router.get(
    "/tickets",
    summary="获取巡检工单列表",
    description="获取修复工单列表，支持状态和风险等级过滤。",
)
async def get_tickets(
    session: Annotated[AsyncSession, Depends(get_db)],
    status: str | None = Query(default=None, description="工单状态过滤"),
    risk_level: str | None = Query(default=None, description="风险等级过滤"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=200),
) -> dict[str, Any]:
    """获取巡检工单列表."""
    stmt = select(RemediationTicket).order_by(RemediationTicket.created_at.desc())
    count_stmt = select(func.count()).select_from(RemediationTicket)

    if status:
        stmt = stmt.where(RemediationTicket.status == status)
        count_stmt = count_stmt.where(RemediationTicket.status == status)
    if risk_level:
        stmt = stmt.where(RemediationTicket.risk_level == risk_level)
        count_stmt = count_stmt.where(RemediationTicket.risk_level == risk_level)

    offset = (page - 1) * page_size
    stmt = stmt.limit(page_size).offset(offset)

    result = await session.execute(stmt)
    items = list(result.scalars().all())

    total_result = await session.execute(count_stmt)
    total = total_result.scalar() or 0

    return {
        "items": [_serialize_check_result(r) for r in items],
        "total": total,
        "page": page,
        "page_size": page_size,
    }


def _serialize_check_result(r) -> dict:
    """Serialize CheckResult ORM to dict."""
    return {
        "id": r.id,
        "run_id": r.run_id,
        "check_unit_id": r.check_unit_id,
        "target_type": r.target_type,
        "target_id": r.target_id,
        "target_name": r.target_name,
        "raw_value": r.raw_value,
        "parsed_value": r.parsed_value,
        "status": r.status,
        "reason": r.reason,
        "threshold_warn": r.threshold_warn,
        "threshold_crit": r.threshold_crit,
        "skipped": r.skipped,
        "skip_reason": r.skip_reason,
        "ticket_id": r.ticket_id,
        "duration_ms": r.duration_ms,
        "created_at": r.created_at.isoformat() if r.created_at else None,
    }


# ─── HST Run Endpoint ─────────────────────────────────────────

@router.post(
    "/hst-run",
    summary="运行 HST 健康检查",
    description="使用 HST 检查框架对 vSphere 平台执行完整的健康检查。",
)
async def run_hst_inspection(
    user: CurrentUser,
    session: Annotated[AsyncSession, Depends(get_db)],
) -> dict[str, Any]:
    """运行 HST 健康检查（vSphere 专用）。"""
    from app.services.hst_engine import get_hst_engine
    from app.platforms.factory import get_adapter
    from app.platforms import PlatformType
    from app.models.platform import PlatformRecord
    from app.core.credentials import get_credential_manager
    from sqlalchemy import select

    # Find first connected vSphere platform
    stmt = select(PlatformRecord).where(
        PlatformRecord.platform_type == "vsphere",
        PlatformRecord.connected.is_(True),
    )
    result = await session.execute(stmt)
    platform = result.scalar_one_or_none()

    if platform is None:
        raise HTTPException(status_code=404, detail="No connected vSphere platform found")

    # Get adapter and ServiceInstance
    cm = get_credential_manager()
    password = ""
    if platform.password:
        try:
            password = cm.decrypt_password(platform.password)
        except Exception:
            raise HTTPException(status_code=500, detail="Failed to decrypt platform password")

    config = {
        "host": platform.host,
        "port": platform.port,
        "username": platform.username,
        "password": password,
        "verify_ssl": platform.verify_ssl,
    }

    try:
        adapter = get_adapter(PlatformType.VSPHERE, config)
        si = await adapter._get_si()
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to connect to vSphere: {e}")

    # Run HST checks
    engine = get_hst_engine()
    result = await engine.run_all_checks(session, si, platform_name=platform.name)
    return result


# ─── Report Export Endpoints ───────────────────────────────────

@router.get(
    "/report/excel",
    summary="导出巡检报告 (Excel)",
    description="导出最近一次巡检结果为 Excel 报告。",
)
async def export_excel_report(
    session: Annotated[AsyncSession, Depends(get_db)],
):
    """导出 Excel 巡检报告。"""
    from app.services.hst_report import generate_excel_report
    from fastapi.responses import FileResponse

    # Get latest run results
    results = await _get_latest_results(session)
    summary = await _get_latest_summary(session)

    if not results:
        raise HTTPException(status_code=404, detail="No inspection results found")

    path = generate_excel_report(results, summary)
    return FileResponse(path, filename=os.path.basename(path),
                        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")


@router.get(
    "/report/html",
    summary="导出巡检报告 (HTML)",
    description="导出最近一次巡检结果为 HTML 报告。",
)
async def export_html_report(
    session: Annotated[AsyncSession, Depends(get_db)],
):
    """导出 HTML 巡检报告。"""
    from app.services.hst_report import generate_html_report
    from fastapi.responses import FileResponse

    results = await _get_latest_results(session)
    summary = await _get_latest_summary(session)

    if not results:
        raise HTTPException(status_code=404, detail="No inspection results found")

    path = generate_html_report(results, summary)
    return FileResponse(path, filename=os.path.basename(path), media_type="text/html")


async def _get_latest_results(session) -> list[dict]:
    """Helper: get all results from the latest inspection run."""
    from app.models.inspection_run import InspectionRun

    latest_stmt = select(InspectionRun.id).order_by(InspectionRun.created_at.desc()).limit(1)
    latest_result = await session.execute(latest_stmt)
    run_id = latest_result.scalar_one_or_none()

    if not run_id:
        return []

    stmt = select(CheckResult).where(CheckResult.run_id == run_id)
    result = await session.execute(stmt)
    items = result.scalars().all()
    return [_serialize_check_result(r) for r in items]


async def _get_latest_summary(session) -> dict:
    """Helper: get summary from the latest inspection run."""
    from app.models.inspection_run import InspectionRun

    stmt = select(InspectionRun).order_by(InspectionRun.created_at.desc()).limit(1)
    result = await session.execute(stmt)
    run = result.scalar_one_or_none()

    if not run:
        return {}

    return {
        "total": run.total_checks or 0,
        "passed": run.passed or 0,
        "warnings": run.warnings or 0,
        "criticals": run.criticals or 0,
        "errors": run.errors or 0,
        "health_score": run.health_score or 0,
        "started_at": run.started_at.isoformat() if run.started_at else None,
        "finished_at": run.finished_at.isoformat() if run.finished_at else None,
    }


# ─── Scheduled Inspection Endpoints ───────────────────────────

@router.get("/schedules", summary="获取巡检计划列表")
async def list_schedules(session: Annotated[AsyncSession, Depends(get_db)]):
    from app.services.inspection_scheduler import InspectionSchedule
    stmt = select(InspectionSchedule).order_by(InspectionSchedule.id)
    result = await session.execute(stmt)
    items = result.scalars().all()
    return {"items": [
        {
            "id": s.id, "name": s.name, "schedule_type": s.schedule_type,
            "schedule_time": s.schedule_time, "schedule_day": s.schedule_day,
            "platforms": s.platforms, "categories": s.categories,
            "enabled": s.enabled, "last_run_at": s.last_run_at.isoformat() if s.last_run_at else None,
            "last_run_status": s.last_run_status,
        } for s in items
    ], "total": len(items)}


@router.post("/schedules", summary="创建巡检计划")
async def create_schedule(
    data: dict[str, Any],
    session: Annotated[AsyncSession, Depends(get_db)],
):
    from app.services.inspection_scheduler import InspectionSchedule
    schedule = InspectionSchedule(
        name=data.get("name", "Scheduled Inspection"),
        schedule_type=data.get("schedule_type", "daily"),
        schedule_time=data.get("schedule_time", "02:00"),
        schedule_day=data.get("schedule_day"),
        platforms=data.get("platforms"),
        categories=data.get("categories"),
        enabled=data.get("enabled", True),
    )
    session.add(schedule)
    await session.commit()
    return {"id": schedule.id, "status": "created"}


@router.delete("/schedules/{schedule_id}", summary="删除巡检计划")
async def delete_schedule(
    schedule_id: int,
    session: Annotated[AsyncSession, Depends(get_db)],
):
    from app.services.inspection_scheduler import InspectionSchedule
    schedule = await session.get(InspectionSchedule, schedule_id)
    if not schedule:
        raise HTTPException(status_code=404, detail="Schedule not found")
    await session.delete(schedule)
    await session.commit()
    return {"status": "deleted"}


@router.patch("/schedules/{schedule_id}", summary="更新巡检计划")
async def update_schedule(
    schedule_id: int,
    data: dict[str, Any],
    session: Annotated[AsyncSession, Depends(get_db)],
):
    from app.services.inspection_scheduler import InspectionSchedule
    schedule = await session.get(InspectionSchedule, schedule_id)
    if not schedule:
        raise HTTPException(status_code=404, detail="Schedule not found")
    for key in ["name", "schedule_type", "schedule_time", "schedule_day", "platforms", "categories", "enabled"]:
        if key in data:
            setattr(schedule, key, data[key])
    await session.commit()
    return {"status": "updated"}
