"""MigrationPlan model — tracks infrastructure migration plans.

Supports cross-platform migration workflows (VMware → KVM, etc.)
"""
from __future__ import annotations

from datetime import datetime
from enum import Enum as PyEnum

from sqlalchemy import JSON, DateTime, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin


class MigrationStatus(str, PyEnum):
    """Migration plan lifecycle states."""
    DRAFT = "draft"
    APPROVED = "approved"
    EXECUTING = "executing"
    COMPLETED = "completed"
    FAILED = "failed"
    ROLLED_BACK = "rolled_back"
    CANCELLED = "cancelled"


class MigrationPlan(Base, TimestampMixin):
    """Infrastructure migration plan."""

    __tablename__ = "migration_plans"

    id: Mapped[str] = mapped_column(String(50), primary_key=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)

    # Source and target
    source_platform: Mapped[str] = mapped_column(String(50), nullable=False)
    target_platform: Mapped[str] = mapped_column(String(50), nullable=False)
    source_asset_id: Mapped[str | None] = mapped_column(String(100))
    target_asset_id: Mapped[str | None] = mapped_column(String(100))

    # Status (indexed via __table_args__)
    status: Mapped[str] = mapped_column(
        String(30), default=MigrationStatus.DRAFT
    )
    progress_pct: Mapped[int] = mapped_column(Integer, default=0)

    # Plan details
    steps: Mapped[dict | None] = mapped_column(JSON)
    # steps: [{"action": "...", "status": "...", "result": {...}}, ...]
    current_step: Mapped[int] = mapped_column(Integer, default=0)
    total_steps: Mapped[int] = mapped_column(Integer, default=0)

    # Execution
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    error_message: Mapped[str | None] = mapped_column(Text)

    # Approval
    approved_by: Mapped[str | None] = mapped_column(String(100))
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    # Rollback
    rollback_plan: Mapped[dict | None] = mapped_column(JSON)
    rollback_executed: Mapped[bool] = mapped_column(default=False)

    # Metadata
    created_by: Mapped[str | None] = mapped_column(String(100))
    tags: Mapped[dict | None] = mapped_column(JSON)

    __table_args__ = (
        Index("ix_migration_plans_status", "status"),
        Index("ix_migration_plans_source_target", "source_platform", "target_platform"),
    )

    def __repr__(self) -> str:
        return f"<MigrationPlan(id={self.id!r}, status={self.status})>"
