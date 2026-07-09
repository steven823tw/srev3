"""CheckResult model — individual check outcome within an inspection run."""
from __future__ import annotations

from datetime import datetime
from enum import Enum as PyEnum

from sqlalchemy import JSON, Boolean, DateTime, Float, ForeignKey, Index, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class CheckStatus(str, PyEnum):
    """Check result status."""
    PASS = "pass"
    WARNING = "warning"
    CRITICAL = "critical"
    ERROR = "error"
    SKIPPED = "skipped"


class CheckResult(Base):
    """Individual check outcome."""

    __tablename__ = "check_results"

    id: Mapped[str] = mapped_column(String(50), primary_key=True)
    run_id: Mapped[str] = mapped_column(
        String(50), ForeignKey("inspection_runs.id"), index=True
    )
    check_unit_id: Mapped[str] = mapped_column(
        String(50), ForeignKey("check_units.id"), index=True
    )

    # Target
    target_type: Mapped[str | None] = mapped_column(String(30))
    target_id: Mapped[str | None] = mapped_column(String(255))
    target_name: Mapped[str | None] = mapped_column(String(255))

    # Collection
    raw_value: Mapped[dict | None] = mapped_column(JSON)
    parsed_value: Mapped[float | None] = mapped_column(Float)

    # Analysis
    status: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    reason: Mapped[str | None] = mapped_column(Text)
    threshold_warn: Mapped[float | None] = mapped_column(Float)
    threshold_crit: Mapped[float | None] = mapped_column(Float)

    # Dependency
    skipped: Mapped[bool] = mapped_column(Boolean, default=False)
    skip_reason: Mapped[str | None] = mapped_column(String(500))

    # Ticket linkage
    ticket_id: Mapped[str | None] = mapped_column(String(50))

    # Timing
    duration_ms: Mapped[int | None] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    # Composite indexes for common queries
    __table_args__ = (
        Index("ix_check_results_run_status", "run_id", "status"),
        Index("ix_check_results_unit_target", "check_unit_id", "target_name"),
        Index("ix_check_results_created", "created_at"),
    )

    def __repr__(self) -> str:
        return f"<CheckResult(id={self.id!r}, status={self.status}, unit={self.check_unit_id})>"
