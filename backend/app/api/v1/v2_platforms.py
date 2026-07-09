"""Platform API endpoints — SREv4 multi-platform adapter framework.

Provides a unified CRUD + sync interface for heterogeneous infrastructure
platforms (vSphere, KVM, FusionCompute, CNware, OpenStack, SSH/Linux, etc.).

All endpoints use PlatformService from app.services.v2.platform_service.
The service is request-scoped (bound to the DB session via dependency injection).
"""
from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.dependencies import CurrentUser
from app.services.v2.platform_service import PlatformService

router = APIRouter(prefix="/platforms", tags=["Platforms V2"])

# ---------------------------------------------------------------------------
# Pydantic request schemas
# ---------------------------------------------------------------------------


class PlatformCreateRequest(BaseModel):
    """Request body to register a new platform."""

    name: str = Field(..., min_length=1, max_length=128, description="平台显示名")
    platform_type: str = Field(
        ...,
        description="平台适配器类型 (vsphere / kvm / fusioncompute / cnware / openstack / ssh_linux)",
    )
    host: str = Field("localhost", max_length=255)
    port: int = Field(0, ge=0, le=65535)
    username: str = Field("", max_length=128)
    password: str = Field("", max_length=255)
    verify_ssl: bool = False
    extra: dict[str, Any] | None = None


class PlatformUpdateRequest(BaseModel):
    """Request body for partial platform update (PUT)."""

    name: str | None = Field(None, min_length=1, max_length=128)
    host: str | None = Field(None, max_length=255)
    port: int | None = Field(None, ge=0, le=65535)
    username: str | None = Field(None, max_length=128)
    password: str | None = Field(None, max_length=255)
    verify_ssl: bool | None = None
    extra: dict[str, Any] | None = None


# ---------------------------------------------------------------------------
# Service dependency — request-scoped PlatformService
# ---------------------------------------------------------------------------


def get_platform_service(session: AsyncSession = Depends(get_db)) -> PlatformService:
    """Return a PlatformService bound to the current DB session."""
    return PlatformService(session)


# ---------------------------------------------------------------------------
# Endpoints — service is request-scoped, no session passed explicitly
# ---------------------------------------------------------------------------


@router.get("", summary="List platforms")
async def list_platforms(
    service: PlatformService = Depends(get_platform_service),
) -> dict[str, Any]:
    """获取所有已注册平台列表。"""
    items = await service.list_platforms()
    # Convert SimpleNamespace objects to dicts for JSON serialization
    items = [vars(item) for item in items]
    return {"items": items, "total": len(items)}


@router.get(
    "/{platform_id}",
    summary="Get platform",
    responses={404: {"description": "Platform not found"}},
)
async def get_platform(
    platform_id: int,
    service: PlatformService = Depends(get_platform_service),
) -> dict[str, Any]:
    """获取单个平台详情。"""
    result = await service.get_platform(platform_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Platform not found")
    return vars(result)


@router.post(
    "",
    status_code=201,
    summary="Register platform",
)
async def create_platform(
    data: PlatformCreateRequest,
    user: CurrentUser,
    service: PlatformService = Depends(get_platform_service),
) -> dict[str, Any]:
    """注册新平台（密码由 CredentialManager 加密后入库）。"""
    result = await service.create_platform(
        data=data.model_dump(),
        user_id=user,
    )
    # result is a SimpleNamespace on success, dict on failure
    if hasattr(result, "success") and result.success is False:
        raise HTTPException(status_code=400, detail=result.error)
    if isinstance(result, dict) and result.get("success") is False:
        raise HTTPException(status_code=400, detail=result.get("error", "创建失败"))
    return vars(result) if not isinstance(result, dict) else result


@router.put(
    "/{platform_id}",
    summary="Update platform",
    responses={404: {"description": "Platform not found"}},
)
async def update_platform(
    platform_id: int,
    data: PlatformUpdateRequest,
    user: CurrentUser,
    service: PlatformService = Depends(get_platform_service),
) -> dict[str, Any]:
    """更新平台配置（patch 语义：仅更新提供的字段）。"""
    result = await service.update_platform(
        platform_id=platform_id,
        data=data.model_dump(exclude_unset=True),
        user_id=user,
    )
    if isinstance(result, dict) and result.get("success") is False:
        raise HTTPException(status_code=404, detail=result.get("error", "更新失败"))
    return vars(result) if not isinstance(result, dict) else result


@router.delete(
    "/{platform_id}",
    summary="Delete platform",
    responses={404: {"description": "Platform not found"}},
)
async def delete_platform(
    platform_id: int,
    service: PlatformService = Depends(get_platform_service),
) -> dict[str, Any]:
    """删除平台注册。"""
    await service.delete_platform(platform_id)
    return {"success": True}


@router.post(
    "/{platform_id}/test",
    summary="Test platform connection",
    responses={404: {"description": "Platform not found"}},
)
async def test_platform_connection(
    platform_id: int,
    service: PlatformService = Depends(get_platform_service),
) -> dict[str, Any]:
    """测试平台连接，返回 {success, version, latency_ms, detail}。"""
    result = await service.test_connection(platform_id)
    return result


@router.post(
    "/{platform_id}/sync",
    summary="Sync platform devices",
    responses={404: {"description": "Platform not found"}},
)
async def sync_platform_devices(
    platform_id: int,
    service: PlatformService = Depends(get_platform_service),
) -> dict[str, Any]:
    """同步单个平台的设备到本地资产表。"""
    return await service.sync_devices(platform_id)


@router.post(
    "/sync-all",
    summary="Sync all platforms",
)
async def sync_all_platforms(
    service: PlatformService = Depends(get_platform_service),
) -> dict[str, Any]:
    """同步所有已连接平台的设备。"""
    return await service.sync_all_platforms()


@router.get(
    "/inventory/summary",
    summary="Inventory summary",
)
async def get_inventory_summary(
    service: PlatformService = Depends(get_platform_service),
) -> dict[str, Any]:
    """获取所有平台的库存摘要统计。"""
    return await service.get_inventory_summary()
