"""V2 Operations API endpoints — SREv4 operations execution engine.

Provides:
- Operation catalog (list + detail)
- Single operation execution
- Batch execution
- Execution history

All endpoints use OperationService from app.services.v2.operation_service.
"""
from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.dependencies import CurrentUser
from app.services.v2.operation_service import OperationService

router = APIRouter(prefix="/operations", tags=["Operations V2"])

# ---------------------------------------------------------------------------
# Pydantic request schemas
# ---------------------------------------------------------------------------


class OperationExecuteRequest(BaseModel):
    """Request body to execute a single atomic operation."""

    operation_id: str = Field(..., min_length=1, description="原子操作 ID")
    params: dict[str, Any] = Field(default_factory=dict, description="操作参数")

    model_config = ConfigDict(json_schema_extra={
        "example": {"operation_id": "infra.ping", "params": {"target": "web-01"}}
    })


class BatchOperationItem(BaseModel):
    """Single operation within a batch request."""

    operation_id: str = Field(..., min_length=1)
    params: dict[str, Any] = Field(default_factory=dict)


class BatchExecuteRequest(BaseModel):
    """Request body for batch execution."""

    operations: list[BatchOperationItem] = Field(
        ..., min_length=1, description="操作列表"
    )
    stop_on_failure: bool = Field(True, description="遇到失败时停止后续操作")

    model_config = ConfigDict(json_schema_extra={
        "example": {
            "operations": [
                {"operation_id": "infra.ping", "params": {"target": "web-01"}},
                {"operation_id": "infra.dns_check", "params": {"hostname": "example.com"}},
            ],
            "stop_on_failure": True,
        }
    })


# ---------------------------------------------------------------------------
# Service dependency
# ---------------------------------------------------------------------------


def get_operation_service(session: AsyncSession = Depends(get_db)) -> OperationService:
    """Return an OperationService bound to the current DB session."""
    return OperationService(session)


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------


@router.get("", summary="List available operations")
async def list_operations(
    category: str | None = Query(None, description="按分类筛选"),
    risk_level: str | None = Query(None, description="按风险等级筛选"),
    service: OperationService = Depends(get_operation_service),
) -> dict[str, Any]:
    """获取可用原子操作目录（90 个注册操作）。"""
    items = service.list_operations(category=category, risk_level=risk_level)
    return {"items": items, "total": len(items)}


@router.get(
    "/{operation_id}",
    summary="Get operation detail",
    responses={404: {"description": "Operation not found"}},
)
async def get_operation(
    operation_id: str,
    service: OperationService = Depends(get_operation_service),
) -> dict[str, Any]:
    """获取单个操作的详细定义（参数 schema、风险等级等）。"""
    result = service.get_operation(operation_id)
    if result is None:
        raise HTTPException(status_code=404, detail=f"Operation '{operation_id}' not found")
    return result


@router.post(
    "/execute",
    summary="Execute single operation",
)
async def execute_operation(
    data: OperationExecuteRequest,
    user: CurrentUser,
    service: OperationService = Depends(get_operation_service),
) -> dict[str, Any]:
    """执行单个原子操作。"""
    result = await service.execute(
        operation_id=data.operation_id,
        params=data.params,
        user_id=user,
    )
    if not result.success:
        raise HTTPException(status_code=400, detail=result.error or "执行失败")
    return vars(result)


@router.post(
    "/batch",
    summary="Execute batch operations",
)
async def execute_batch(
    data: BatchExecuteRequest,
    user: CurrentUser,
    service: OperationService = Depends(get_operation_service),
) -> dict[str, Any]:
    """批量执行多个原子操作。"""
    ops = [op.model_dump() for op in data.operations]
    result = await service.execute_batch(
        operations=ops,
        user_id=user,
        stop_on_failure=data.stop_on_failure,
    )
    # Convert nested SimpleNamespaces to dicts
    result_dict = vars(result)
    result_dict["results"] = [vars(r) for r in result.results]
    return result_dict


@router.get(
    "/history/recent",
    summary="Get execution history",
)
async def get_execution_history(
    limit: int = Query(50, ge=1, le=200, description="返回条数"),
    service: OperationService = Depends(get_operation_service),
) -> dict[str, Any]:
    """获取最近的执行历史记录。"""
    history = service.get_history(limit=limit)
    return {"items": history, "total": len(history)}
