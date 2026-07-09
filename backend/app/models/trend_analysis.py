"""TrendAnalysis model — stores trend analysis results for metrics."""
from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, Float, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class TrendAnalysis(Base):
    """Trend analysis result for a metric."""

    __tablename__ = "trend_analyses"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    metric_name: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    platform: Mapped[str] = mapped_column(String(50), nullable=False)
    target: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    slope_7d: Mapped[float | None] = mapped_column(Float)
    slope_30d: Mapped[float | None] = mapped_column(Float)
    slope_change_pct: Mapped[float | None] = mapped_column(Float)
    predicted_threshold_date: Mapped[datetime | None] = mapped_column(DateTime)
    confidence: Mapped[float | None] = mapped_column(Float)
    analysed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    def __repr__(self) -> str:
        return (
            f"<TrendAnalysis(metric={self.metric_name}, target={self.target}, "
            f"slope_7d={self.slope_7d})>"
        )
