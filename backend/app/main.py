"""SREv4 FastAPI 应用工厂.

创建并配置 FastAPI 应用，包含：
- CORS 中间件
- 全局错误处理
- V2 API 路由注册
- 健康检查端点
"""
from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import get_settings
from app.api.router import api_router


def create_app() -> FastAPI:
    """创建并配置 FastAPI 应用."""
    settings = get_settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        """应用生命周期管理."""
        print(f"[SREv4] Starting in {settings.APP_ENV} mode")
        # Auto-create database tables on startup
        from app.core.database import _get_engine
        from app.models import Base
        engine = _get_engine()
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        print("[SREv4] Database tables ensured")
        yield
        print("[SREv4] Shutting down...")

    app = FastAPI(
        title="SREv4 API",
        description="多平台统一纳管系统 — 支持 vSphere/FusionCompute/CNware/OpenStack/KVM",
        version="4.0.0",
        lifespan=lifespan,
    )

    # CORS 中间件
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
        allow_headers=["*"],
    )

    # 全局错误处理
    @app.exception_handler(Exception)
    async def global_exception_handler(request, exc):
        import structlog
        structlog.get_logger("app").error("unhandled_exception", error=str(exc), path=str(request.url))
        message = "服务器内部错误，请稍后重试" if settings.is_production else str(exc)
        return JSONResponse(
            status_code=500,
            content={"success": False, "error": {"code": "INTERNAL_ERROR", "message": message}},
        )

    # 健康检查
    @app.get("/health", tags=["Health"])
    async def health_check():
        return {"status": "ok", "version": "4.0.0"}

    # 注册 V2 API 路由
    app.include_router(api_router, prefix="/api")

    return app


app = create_app()
