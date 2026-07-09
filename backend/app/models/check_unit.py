"""CheckUnit model — registry of inspection check items.

Each check unit defines what to collect, how to analyse, and what
risk level the result carries.
"""
from __future__ import annotations

from enum import Enum as PyEnum

from sqlalchemy import JSON, Boolean, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin


class RiskLevel(str, PyEnum):
    """Risk levels for check results."""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class RemediationType(str, PyEnum):
    """How remediation is handled."""
    AUTO = "auto"
    CONFIRM = "confirm"
    MANUAL = "manual"


class CheckUnit(Base, TimestampMixin):
    """Registry of inspection check items."""

    __tablename__ = "check_units"

    id: Mapped[str] = mapped_column(String(50), primary_key=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    category: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    platform: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    target_type: Mapped[str] = mapped_column(String(30), nullable=False)

    # Collector
    collector_type: Mapped[str] = mapped_column(String(50), nullable=False)
    collector_cmd: Mapped[str] = mapped_column(Text, nullable=False)
    collector_args_schema: Mapped[dict | None] = mapped_column(JSON)

    # Analyzer
    analyzer_type: Mapped[str] = mapped_column(String(50), nullable=False)
    threshold_config: Mapped[dict | None] = mapped_column(JSON)
    expected_values: Mapped[list | None] = mapped_column(JSON)

    # Risk
    risk_level: Mapped[str] = mapped_column(String(20), default="low")
    remediation_type: Mapped[str | None] = mapped_column(String(50))
    remediation_description: Mapped[str | None] = mapped_column(Text)

    # Schedule
    default_interval_min: Mapped[int] = mapped_column(Integer, default=1440)
    priority: Mapped[int] = mapped_column(Integer, default=5)
    timeout_sec: Mapped[int] = mapped_column(Integer, default=300)

    # Dependencies
    depends_on: Mapped[list | None] = mapped_column(JSON)
    correlates_with: Mapped[list | None] = mapped_column(JSON)

    enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    tags: Mapped[list | None] = mapped_column(JSON)
    description: Mapped[str | None] = mapped_column(Text)

    def __repr__(self) -> str:
        return f"<CheckUnit(id={self.id!r}, platform={self.platform}, category={self.category})>"
