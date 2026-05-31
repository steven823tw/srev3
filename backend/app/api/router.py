"""Main API router.

Registers all v1 sub-routers under the configured API prefix.
Health probes are mounted separately at root level for Kubernetes
and load balancer access.
"""
from __future__ import annotations

from fastapi import APIRouter

from app.api.v1 import alerts, atomics, assets, chat, dashboard, health, operations

# API router with /v1 prefix for all business endpoints.
api_router = APIRouter()

# V1 API endpoints (will be mounted under /api/v1 in main.py).
api_router.include_router(assets.router, prefix="/v1")
api_router.include_router(alerts.router, prefix="/v1")
api_router.include_router(operations.router, prefix="/v1")
api_router.include_router(chat.router, prefix="/v1")
api_router.include_router(dashboard.router, prefix="/v1")
api_router.include_router(atomics.router, prefix="/v1")

# Health probes are mounted separately at root level (/health, /ready,
# /health/db, /health/redis) in main.py.
health_router = health.router
