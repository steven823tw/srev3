# -*- coding: utf-8 -*-
"""Seed bootstrap admin user and default RBAC permissions.

Safe to run multiple times — skips creation if admin already exists.

Usage:
    python -m app.seed.seed_admin
"""
from __future__ import annotations

import asyncio
import sys

from sqlalchemy import select

from app.core.database import _get_session_factory, _get_engine
from app.models.base import Base
from app.models.rbac import Role, UserRecord, PermissionRecord
from app.services.v2.rbac_service import RBACService, DEFAULT_PERMISSIONS

ADMIN_USERNAME = "admin"
ADMIN_PASSWORD = "Admin@123"
ADMIN_EMAIL = "admin@sre.local"


async def seed() -> None:
    """Create admin user and seed RBAC permissions."""
    engine = _get_engine()

    # Ensure tables exist
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    factory = _get_session_factory()
    async with factory() as session:
        # --- Check if admin already exists ---
        existing = await session.execute(
            select(UserRecord).where(UserRecord.username == ADMIN_USERNAME)
        )
        if existing.scalar_one_or_none() is not None:
            print(f"[OK] Admin user '{ADMIN_USERNAME}' already exists. Skipping.")
        else:
            service = RBACService(session)
            await service.create_user(
                username=ADMIN_USERNAME,
                password=ADMIN_PASSWORD,
                role=Role.ADMIN.value,
                email=ADMIN_EMAIL,
            )
            print(f"[OK] Admin user '{ADMIN_USERNAME}' created (password: {ADMIN_PASSWORD}).")

        # --- Seed RBAC permissions ---
        count = await session.execute(select(PermissionRecord))
        if count.scalars().first() is not None:
            print("[OK] RBAC permissions already seeded. Skipping.")
        else:
            for perm in DEFAULT_PERMISSIONS:
                session.add(PermissionRecord(**perm))
            await session.commit()
            print(f"[OK] Seeded {len(DEFAULT_PERMISSIONS)} RBAC permissions.")


def main() -> None:
    """Entry point for `python -m app.seed.seed_admin`."""
    asyncio.run(seed())


if __name__ == "__main__":
    main()
