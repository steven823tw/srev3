"""RemediationTicket model — auto-generated work orders from inspection findings."""
from __future__ import annotations

from enum import Enum as PyEnum

from sqlalchemy import JSON, Boolean, ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin


class TicketStatus(str, PyEnum):
    """Ticket lifecycle states."""
    OPEN = "open"
    PENDING_APPROVAL = "pending_approval"
    APPROVED = "approved"
    AUTO_EXECUTING = "auto_executing"
    EXECUTING = "executing"
    SUCCESS = "success"
    FAILED = "failed"
    VERIFIED = "verified"
    CLOSED = "closed"


class RemediationTicket(Base, TimestampMixin):
    """Auto-generated work order from inspection findings."""

    __tablename__ = "remediation_tickets"

    id: Mapped[str] = mapped_column(String(50), primary_key=True)
    check_result_id: Mapped[str | None] = mapped_column(
        String(50), ForeignKey("check_results.id")
    )
    incident_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("alerts.id")
    )

    # Classification
    risk_level: Mapped[str] = mapped_column(String(20), nullable=False)
    remediation_type: Mapped[str] = mapped_column(String(50), nullable=False)
    category: Mapped[str | None] = mapped_column(String(50), index=True)

    # Target
    target_type: Mapped[str | None] = mapped_column(String(30))
    target_id: Mapped[str | None] = mapped_column(String(255))
    target_name: Mapped[str | None] = mapped_column(String(255))
    platform: Mapped[str | None] = mapped_column(String(50))

    # Content
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    recommended_action: Mapped[str | None] = mapped_column(Text)

    # Status
    status: Mapped[str] = mapped_column(String(30), default="open", index=True)
    assigned_to: Mapped[str | None] = mapped_column(String(100))
    approved_by: Mapped[str | None] = mapped_column(String(100))
    playbook_id: Mapped[str | None] = mapped_column(String(100))
    execution_result: Mapped[dict | None] = mapped_column(JSON)
    retry_count: Mapped[int] = mapped_column(Integer, default=0)
    verify_passed: Mapped[bool | None] = mapped_column(Boolean)

    # Composite indexes for common queries
    __table_args__ = (
        Index("ix_tickets_status_risk", "status", "risk_level"),
        Index("ix_tickets_platform_category", "platform", "category"),
        Index("ix_tickets_created", "created_at"),
    )

    def __repr__(self) -> str:
        try:
            return f"<RemediationTicket(id={self.id!r}, status={self.status})>"
        except Exception:
            return f"<RemediationTicket(id={self.id!r})>"
