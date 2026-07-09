# -*- coding: utf-8 -*-
"""SREv4 RBAC Service — user management and permission checking.

Provides:
- create_user / authenticate / list_users / update_user / delete_user
- check_permission (resource-action granularity)
- seed_default_permissions (RBAC matrix)

Password hashing requires bcrypt (mandatory dependency).
"""
from __future__ import annotations

from datetime import datetime, timezone
from types import SimpleNamespace
from typing import Any

import bcrypt
import structlog
from sqlalchemy import select

from app.models.rbac import PermissionRecord, Role, UserRecord

logger = structlog.get_logger(__name__)


def _hash_password(password: str) -> str:
    """Hash password using bcrypt."""
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


def _verify_password(password: str, password_hash: str) -> bool:
    """Verify password against bcrypt hash."""
    return bcrypt.checkpw(password.encode(), password_hash.encode())


# Default RBAC matrix
DEFAULT_PERMISSIONS: list[dict[str, str]] = [
    # admin: full access
    {"role": Role.ADMIN.value, "resource": "platform", "action": "create"},
    {"role": Role.ADMIN.value, "resource": "platform", "action": "read"},
    {"role": Role.ADMIN.value, "resource": "platform", "action": "update"},
    {"role": Role.ADMIN.value, "resource": "platform", "action": "delete"},
    {"role": Role.ADMIN.value, "resource": "asset", "action": "create"},
    {"role": Role.ADMIN.value, "resource": "asset", "action": "read"},
    {"role": Role.ADMIN.value, "resource": "asset", "action": "update"},
    {"role": Role.ADMIN.value, "resource": "asset", "action": "delete"},
    {"role": Role.ADMIN.value, "resource": "inspection", "action": "create"},
    {"role": Role.ADMIN.value, "resource": "inspection", "action": "read"},
    {"role": Role.ADMIN.value, "resource": "inspection", "action": "update"},
    {"role": Role.ADMIN.value, "resource": "inspection", "action": "delete"},
    {"role": Role.ADMIN.value, "resource": "inspection", "action": "execute"},
    {"role": Role.ADMIN.value, "resource": "operation", "action": "create"},
    {"role": Role.ADMIN.value, "resource": "operation", "action": "read"},
    {"role": Role.ADMIN.value, "resource": "operation", "action": "update"},
    {"role": Role.ADMIN.value, "resource": "operation", "action": "delete"},
    {"role": Role.ADMIN.value, "resource": "operation", "action": "execute"},
    {"role": Role.ADMIN.value, "resource": "user", "action": "create"},
    {"role": Role.ADMIN.value, "resource": "user", "action": "read"},
    {"role": Role.ADMIN.value, "resource": "user", "action": "update"},
    {"role": Role.ADMIN.value, "resource": "user", "action": "delete"},
    # operator: read + execute
    {"role": Role.OPERATOR.value, "resource": "platform", "action": "read"},
    {"role": Role.OPERATOR.value, "resource": "asset", "action": "read"},
    {"role": Role.OPERATOR.value, "resource": "inspection", "action": "read"},
    {"role": Role.OPERATOR.value, "resource": "inspection", "action": "execute"},
    {"role": Role.OPERATOR.value, "resource": "operation", "action": "read"},
    {"role": Role.OPERATOR.value, "resource": "operation", "action": "execute"},
    # viewer: read-only
    {"role": Role.VIEWER.value, "resource": "platform", "action": "read"},
    {"role": Role.VIEWER.value, "resource": "asset", "action": "read"},
    {"role": Role.VIEWER.value, "resource": "inspection", "action": "read"},
    {"role": Role.VIEWER.value, "resource": "operation", "action": "read"},
]


class RBACService:
    """SREv4 RBAC service for user and permission management."""

    def __init__(self, session) -> None:
        self._session = session

    # ------------------------------------------------------------------
    # User CRUD
    # ------------------------------------------------------------------

    async def create_user(
        self,
        username: str,
        password: str,
        role: str = Role.VIEWER.value,
        email: str | None = None,
    ) -> SimpleNamespace:
        """Create a new user with hashed password.

        Returns:
            SimpleNamespace with user fields (no password_hash).
        """
        user = UserRecord(
            username=username,
            password_hash=_hash_password(password),
            role=role,
            email=email,
            is_active=True,
        )
        self._session.add(user)
        await self._session.commit()
        await self._session.refresh(user)
        logger.info("user_created", username=username, role=role)
        return SimpleNamespace(
            id=user.id,
            username=user.username,
            role=user.role,
            email=user.email,
            is_active=user.is_active,
            created_at=user.created_at.isoformat() if user.created_at else None,
        )

    async def authenticate(self, username: str, password: str) -> SimpleNamespace | None:
        """Verify username/password and return user if valid.

        Returns:
            SimpleNamespace with user fields, or None if invalid.
        """
        stmt = select(UserRecord).where(
            UserRecord.username == username,
            UserRecord.is_active == True,  # noqa: E712
        )
        user = (await self._session.execute(stmt)).scalar_one_or_none()

        if user is None or not _verify_password(password, user.password_hash):
            logger.warning("auth_failed", username=username)
            return None

        # Update last login
        user.last_login = datetime.now(timezone.utc).isoformat()
        await self._session.commit()
        logger.info("user_authenticated", username=username)
        return SimpleNamespace(
            id=user.id,
            username=user.username,
            role=user.role,
            email=user.email,
            is_active=user.is_active,
        )

    async def list_users(self) -> list[SimpleNamespace]:
        """Return all users (active and inactive)."""
        stmt = select(UserRecord).order_by(UserRecord.id)
        rows = (await self._session.execute(stmt)).scalars().all()
        return [
            SimpleNamespace(
                id=u.id,
                username=u.username,
                role=u.role,
                email=u.email,
                is_active=u.is_active,
                last_login=u.last_login,
                created_at=u.created_at.isoformat() if u.created_at else None,
            )
            for u in rows
        ]

    async def get_user(self, user_id: int) -> SimpleNamespace | None:
        """Get a single user by ID."""
        stmt = select(UserRecord).where(UserRecord.id == user_id)
        user = (await self._session.execute(stmt)).scalar_one_or_none()
        if user is None:
            return None
        return SimpleNamespace(
            id=user.id,
            username=user.username,
            role=user.role,
            email=user.email,
            is_active=user.is_active,
            last_login=user.last_login,
            created_at=user.created_at.isoformat() if user.created_at else None,
        )

    async def update_user(self, user_id: int, fields: dict[str, Any]) -> SimpleNamespace | None:
        """Patch user fields. Re-hashes password if included."""
        stmt = select(UserRecord).where(UserRecord.id == user_id)
        user = (await self._session.execute(stmt)).scalar_one_or_none()
        if user is None:
            return None

        # Handle password update
        if "password" in fields and fields["password"]:
            user.password_hash = _hash_password(fields["password"])

        # Patch other fields
        updatable = ("username", "role", "email", "is_active")
        for field in updatable:
            if field in fields:
                setattr(user, field, fields[field])

        user.updated_at = datetime.now(timezone.utc)
        await self._session.commit()
        await self._session.refresh(user)
        logger.info("user_updated", user_id=user_id)
        return SimpleNamespace(
            id=user.id,
            username=user.username,
            role=user.role,
            email=user.email,
            is_active=user.is_active,
            last_login=user.last_login,
        )

    async def delete_user(self, user_id: int) -> bool:
        """Soft delete: set is_active=False. Returns True if user existed."""
        stmt = select(UserRecord).where(UserRecord.id == user_id)
        user = (await self._session.execute(stmt)).scalar_one_or_none()
        if user is None:
            return False

        user.is_active = False
        user.updated_at = datetime.now(timezone.utc)
        await self._session.commit()
        logger.info("user_deactivated", user_id=user_id)
        return True

    # ------------------------------------------------------------------
    # Permission management
    # ------------------------------------------------------------------

    async def get_user_role(self, username: str) -> str | None:
        """Get the role of a user by username. Returns None if user not found/inactive."""
        stmt = select(UserRecord).where(
            UserRecord.username == username,
            UserRecord.is_active == True,  # noqa: E712
        )
        user = (await self._session.execute(stmt)).scalar_one_or_none()
        return user.role if user else None

    async def check_permission(self, role: str, resource: str, action: str) -> bool:
        """Check if a role has permission to perform action on resource.

        If no permissions are defined in the system yet (empty table),
        admin role is granted full access (bootstrap mode).
        """
        # Check if any permissions exist at all
        from sqlalchemy import select, func
        count_stmt = select(func.count()).select_from(PermissionRecord)
        total = (await self._session.execute(count_stmt)).scalar_one()

        # If permissions table is empty, only admin can operate (bootstrap)
        if total == 0:
            return role == Role.ADMIN.value

        # Otherwise check specific permission
        stmt = select(PermissionRecord).where(
            PermissionRecord.role == role,
            PermissionRecord.resource == resource,
            PermissionRecord.action == action,
        )
        result = (await self._session.execute(stmt)).scalar_one_or_none()
        return result is not None

    async def list_permissions(self, role: str | None = None) -> list[SimpleNamespace]:
        """List all permissions, optionally filtered by role."""
        stmt = select(PermissionRecord).order_by(PermissionRecord.role, PermissionRecord.resource, PermissionRecord.action)
        if role:
            stmt = stmt.where(PermissionRecord.role == role)
        rows = (await self._session.execute(stmt)).scalars().all()
        return [
            SimpleNamespace(
                id=p.id,
                role=p.role,
                resource=p.resource,
                action=p.action,
            )
            for p in rows
        ]

    async def add_permission(self, role: str, resource: str, action: str) -> SimpleNamespace:
        """Add a new permission. Skips if already exists."""
        # Check for duplicate
        stmt = select(PermissionRecord).where(
            PermissionRecord.role == role,
            PermissionRecord.resource == resource,
            PermissionRecord.action == action,
        )
        existing = (await self._session.execute(stmt)).scalar_one_or_none()
        if existing is not None:
            return SimpleNamespace(
                id=existing.id,
                role=existing.role,
                resource=existing.resource,
                action=existing.action,
            )

        perm = PermissionRecord(role=role, resource=resource, action=action)
        self._session.add(perm)
        await self._session.commit()
        await self._session.refresh(perm)
        logger.info("permission_added", role=role, resource=resource, action=action)
        return SimpleNamespace(
            id=perm.id,
            role=perm.role,
            resource=perm.resource,
            action=perm.action,
        )

    async def seed_default_permissions(self) -> int:
        """Seed the default RBAC permission matrix.

        Returns:
            Number of permissions inserted.
        """
        count = 0
        for perm_data in DEFAULT_PERMISSIONS:
            stmt = select(PermissionRecord).where(
                PermissionRecord.role == perm_data["role"],
                PermissionRecord.resource == perm_data["resource"],
                PermissionRecord.action == perm_data["action"],
            )
            existing = (await self._session.execute(stmt)).scalar_one_or_none()
            if existing is None:
                perm = PermissionRecord(**perm_data)
                self._session.add(perm)
                count += 1

        await self._session.commit()
        logger.info("permissions_seeded", count=count)
        return count
