"""SREv4 API Router — 适配器框架 API.

注册所有 SREv4 路由模块。
"""
from __future__ import annotations

from fastapi import APIRouter

from app.api.v1.v2_alerts import router as v2_alerts_router
from app.api.v1.v2_dashboard import router as v2_dashboard_router
from app.api.v1.v2_inspection import router as v2_inspection_router
from app.api.v1.v2_operations import router as v2_operations_router
from app.api.v1.v2_platforms import router as v2_platforms_router
from app.api.v1.v2_resources import router as v2_resources_router
from app.api.v1.v2_rbac import router as v2_rbac_router
from app.api.v1.v2_audit import router as v2_audit_router

api_router = APIRouter()

# SREv4 V2 API routers（统一前缀 /v1）
api_router.include_router(v2_inspection_router, prefix="/v1")
api_router.include_router(v2_alerts_router, prefix="/v1")
api_router.include_router(v2_platforms_router, prefix="/v1")
api_router.include_router(v2_resources_router, prefix="/v1")
api_router.include_router(v2_dashboard_router, prefix="/v1")
api_router.include_router(v2_operations_router, prefix="/v1")
api_router.include_router(v2_rbac_router, prefix="/v1")
api_router.include_router(v2_audit_router, prefix="/v1")
