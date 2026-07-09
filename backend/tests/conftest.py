"""Shared pytest fixtures for SREv4 backend tests."""
from __future__ import annotations

import asyncio
import os
from collections.abc import AsyncGenerator

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

# Force test environment before any app imports
os.environ["APP_ENV"] = "development"
os.environ["JWT_SECRET_KEY"] = "test-secret-key-for-unit-tests"
os.environ["DEV_DEFAULT_USER"] = "test-user"

from app.core.database import get_db, reset_engine
from app.config import get_settings

# Clear settings cache so env vars take effect
get_settings.cache_clear()

from app.main import create_app


# ---------------------------------------------------------------------------
# Event loop
# ---------------------------------------------------------------------------

@pytest.fixture(scope="session")
def event_loop():
    """Create a single event loop for the entire test session."""
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()


# ---------------------------------------------------------------------------
# Database
# ---------------------------------------------------------------------------

@pytest_asyncio.fixture
async def db_session() -> AsyncGenerator[AsyncSession, None]:
    """Yield a fresh async SQLite session for each test."""
    reset_engine()
    engine = create_async_engine("sqlite+aiosqlite://", echo=False)
    factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    from app.models import Base
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with factory() as session:
        yield session

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)

    await engine.dispose()
    reset_engine()


# ---------------------------------------------------------------------------
# Auth
# ---------------------------------------------------------------------------

@pytest.fixture
def auth_headers():
    """Return headers with a valid JWT token for an admin user."""
    from app.core.security import create_access_token

    token = create_access_token(subject="test-user", extra_claims={"role": "admin"})
    return {"Authorization": f"Bearer {token}"}


# ---------------------------------------------------------------------------
# Seed data fixtures
# ---------------------------------------------------------------------------

@pytest_asyncio.fixture
async def seed_assets(db_session: AsyncSession):
    """Seed test assets into the database."""
    from app.models.asset import Asset, AssetStatus, AssetType, Platform

    assets = [
        Asset(name="web-vm-01", asset_type=AssetType.VM, platform=Platform.VSPHERE,
              status=AssetStatus.RUNNING, ip_address="10.0.0.1"),
        Asset(name="db-server-01", asset_type=AssetType.DATABASE, platform=Platform.VSPHERE,
              status=AssetStatus.RUNNING, ip_address="10.0.0.2"),
        Asset(name="esxi-host-01", asset_type=AssetType.HOST, platform=Platform.VSPHERE,
              status=AssetStatus.RUNNING, ip_address="10.0.0.3"),
    ]
    for a in assets:
        db_session.add(a)
    await db_session.flush()
    return assets


@pytest_asyncio.fixture
async def seed_alerts(db_session: AsyncSession, seed_assets):
    """Seed test alerts into the database."""
    from app.models.alert import Alert, AlertSeverity, AlertStatus

    alerts = [
        Alert(title="High CPU on web-vm-01", severity=AlertSeverity.P1,
              status=AlertStatus.ACTIVE, source="prometheus",
              asset_id=seed_assets[0].id, metric_name="cpu_usage",
              metric_value="95%", threshold="90%"),
        Alert(title="Memory warning on db-server-01", severity=AlertSeverity.P2,
              status=AlertStatus.ACTIVE, source="prometheus",
              asset_id=seed_assets[1].id, metric_name="memory_usage",
              metric_value="85%", threshold="80%"),
    ]
    for a in alerts:
        db_session.add(a)
    await db_session.flush()
    return alerts


# ---------------------------------------------------------------------------
# FastAPI Test Client
# ---------------------------------------------------------------------------

@pytest_asyncio.fixture
async def client(db_session: AsyncSession) -> AsyncGenerator[AsyncClient, None]:
    """Yield an AsyncClient wired to the FastAPI app with test DB session."""
    app = create_app()

    async def _override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = _override_get_db

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as ac:
        yield ac

    app.dependency_overrides.clear()
