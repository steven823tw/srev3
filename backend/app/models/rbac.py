# -*- coding: utf-8 -*-
"""RBAC models — UserRecord and PermissionRecord.

Implements role-based access control for SREv4:
- UserRecord: system users with role assignment and bcrypt-hashed passwords
- PermissionRecord: resource-action granularity for role-based authorization

Roles:
- admin: full access to all resources and actions
- operator: read and execute operations (no create/update/delete)
- viewer: read-only access
"""
from __future__ import annotations

import enum

from sqlalchemy import Boolean, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin


class Role(str, enum.Enum):
    """User role enum for RBAC."""

    ADMIN = "admin"
    OPERATOR = "operator"
    VIEWER = "viewer"


class UserRecord(Base, TimestampMixin):
    """System user record with role-based access control."""

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    username: Mapped[str] = mapped_column(String(128), unique=True, nullable=False, index=True)
    password_hash: Mapped[str] = mapped_column(String(256), nullable=False)
    role: Mapped[str] = mapped_column(String(20), default=Role.VIEWER.value, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    email: Mapped[str | None] = mapped_column(String(256), nullable=True)
    last_login: Mapped[str | None] = mapped_column(String(64), nullable=True)

    # relationships
    audit_logs: Mapped[list["AuditLogRecord"]] = relationship(
        "AuditLogRecord", back_populates="user", lazy="selectin"
    )

    def __repr__(self) -> str:
        return f"<UserRecord(id={self.id}, username={self.username}, role={self.role})>"


class PermissionRecord(Base, TimestampMixin):
    """Permission record for resource-action granularity.

    Defines which role can perform what action on which resource.
    """

    __tablename__ = "permissions"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    role: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    resource: Mapped[str] = mapped_column(String(64), nullable=False)
    action: Mapped[str] = mapped_column(String(32), nullable=False)

    __table_args__ = (
        UniqueConstraint("role", "resource", "action", name="uq_permission_role_resource_action"),
    )

    def __repr__(self) -> str:
        return f"<PermissionRecord(role={self.role}, resource={self.resource}, action={self.action})>"
