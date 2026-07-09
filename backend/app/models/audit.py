# -*- coding: utf-8 -*-
"""Audit log model — immutable record of all state-changing actions.

RBAC-enabled audit model with user tracking and action context.
"""
from __future__ import annotations

from sqlalchemy import ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin


class AuditLogRecord(Base, TimestampMixin):
    """V2 audit trail entry for user actions.

    Records who did what, when, on which resource.
    """

    __tablename__ = "audit_logs_v2"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    username: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    action: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    resource_type: Mapped[str | None] = mapped_column(String(64), nullable=True)
    resource_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    details: Mapped[str | None] = mapped_column(Text, nullable=True)
    ip_address: Mapped[str | None] = mapped_column(String(45), nullable=True)
    status: Mapped[str] = mapped_column(String(20), default="success")

    # relationships
    user: Mapped["UserRecord"] = relationship("UserRecord", back_populates="audit_logs", lazy="selectin")

    def __repr__(self) -> str:
        return f"<AuditLogRecord(id={self.id}, action={self.action}, username={self.username})>"
