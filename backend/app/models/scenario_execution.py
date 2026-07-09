"""Scenario execution model."""
from __future__ import annotations

from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, DateTime, Text, JSON

from app.models.base import Base


class ScenarioExecution(Base):
    """Persistent record of scenario workflow executions."""
    __tablename__ = "scenario_executions"

    id = Column(Integer, primary_key=True, autoincrement=True)
    scenario_id = Column(String(64), nullable=False, index=True)
    scenario_name = Column(String(255), default="")
    status = Column(String(16), default="running")  # running, completed, failed
    params = Column(JSON, default=dict)
    steps_result = Column(JSON, default=list)
    steps = Column(JSON, default=list)
    error = Column(Text, nullable=True)
    started_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    completed_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

