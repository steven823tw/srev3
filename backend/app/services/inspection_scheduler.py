"""Inspection Scheduler — scheduled inspection execution.

Supports daily and weekly scheduled inspections.
Schedules are stored in the database and checked by a background task.
"""
from __future__ import annotations

import asyncio
from datetime import datetime, timezone, timedelta
from typing import Any

import structlog
from sqlalchemy import Column, Integer, String, Boolean, DateTime, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.base import Base, TimestampMixin

logger = structlog.get_logger(__name__)


class InspectionSchedule(Base, TimestampMixin):
    """Scheduled inspection configuration."""
    __tablename__ = "inspection_schedules"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(128), nullable=False)
    schedule_type = Column(String(20), nullable=False)  # "daily" or "weekly"
    schedule_time = Column(String(10), nullable=False, default="02:00")  # HH:MM
    schedule_day = Column(Integer, nullable=True)  # 0=Mon..6=Sun for weekly
    platforms = Column(String(256), nullable=True)  # comma-separated platform names
    categories = Column(String(256), nullable=True)  # comma-separated categories
    enabled = Column(Boolean, default=True)
    last_run_at = Column(DateTime, nullable=True)
    last_run_status = Column(String(20), nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))


# Global scheduler state
_scheduler_task: asyncio.Task | None = None
_scheduler_running = False


def _should_run_now(schedule: InspectionSchedule) -> bool:
    """Check if a schedule should run now."""
    now = datetime.now(timezone.utc)

    # Parse schedule time
    try:
        hour, minute = map(int, schedule.schedule_time.split(":"))
    except (ValueError, AttributeError):
        return False

    # Check if it's the right time (within 5-minute window)
    if now.hour != hour or abs(now.minute - minute) > 2:
        return False

    # Check if already ran today
    if schedule.last_run_at:
        last = schedule.last_run_at
        if last.date() == now.date() and last.hour == hour:
            return False

    # For weekly, check day
    if schedule.schedule_type == "weekly":
        if schedule.schedule_day is not None and now.weekday() != schedule.schedule_day:
            return False

    return True


async def _run_scheduled_inspection(session_factory, schedule: InspectionSchedule):
    """Execute a scheduled inspection."""
    from app.services.hst_engine import get_hst_engine
    from app.platforms.factory import get_adapter
    from app.platforms import PlatformType
    from app.models.platform import PlatformRecord
    from app.core.credentials import get_credential_manager

    logger.info("scheduled_inspection_start", schedule_id=schedule.id, name=schedule.name)

    async with session_factory() as session:
        # Find platform
        platform_name = schedule.platforms.split(",")[0].strip() if schedule.platforms else None
        stmt = select(PlatformRecord).where(PlatformRecord.connected.is_(True))
        if platform_name:
            stmt = stmt.where(PlatformRecord.platform_type == platform_name)
        result = await session.execute(stmt)
        platform = result.scalar_one_or_none()

        if not platform:
            logger.warning("scheduled_inspection_no_platform", schedule_id=schedule.id)
            schedule.last_run_status = "error"
            await session.commit()
            return

        # Connect and run
        cm = get_credential_manager()
        try:
            password = cm.decrypt_password(platform.password) if platform.password else ""
        except Exception:
            password = ""

        config = {
            "host": platform.host, "port": platform.port,
            "username": platform.username, "password": password,
            "verify_ssl": platform.verify_ssl,
        }

        try:
            if platform.platform_type == "vsphere":
                adapter = get_adapter(PlatformType.VSPHERE, config)
                si = await adapter._get_si()
                engine = get_hst_engine()
                result = await engine.run_all_checks(session, si, platform_name=platform.name)
            else:
                # For non-vSphere, run adapter-based inspection
                from app.services.v2.inspection_service import InspectionService
                svc = InspectionService()
                result = await svc.run_inspection(session, platforms=[platform.platform_type])

            schedule.last_run_at = datetime.now(timezone.utc)
            schedule.last_run_status = "success"
            logger.info("scheduled_inspection_done", schedule_id=schedule.id, result=result)
        except Exception as e:
            logger.error("scheduled_inspection_failed", schedule_id=schedule.id, error=str(e))
            schedule.last_run_status = "error"

        await session.commit()


async def _scheduler_loop(session_factory):
    """Background loop that checks schedules every minute."""
    global _scheduler_running
    _scheduler_running = True
    logger.info("inspection_scheduler_started")

    while _scheduler_running:
        try:
            async with session_factory() as session:
                stmt = select(InspectionSchedule).where(InspectionSchedule.enabled.is_(True))
                result = await session.execute(stmt)
                schedules = list(result.scalars().all())

                for schedule in schedules:
                    if _should_run_now(schedule):
                        logger.info("scheduled_inspection_triggered", schedule_id=schedule.id)
                        asyncio.create_task(_run_scheduled_inspection(session_factory, schedule))
        except Exception as e:
            logger.error("scheduler_loop_error", error=str(e))

        await asyncio.sleep(60)  # Check every minute


def start_scheduler(session_factory):
    """Start the background scheduler."""
    global _scheduler_task
    if _scheduler_task is None or _scheduler_task.done():
        _scheduler_task = asyncio.create_task(_scheduler_loop(session_factory))
        logger.info("scheduler_task_created")


def stop_scheduler():
    """Stop the background scheduler."""
    global _scheduler_running
    _scheduler_running = False
    logger.info("scheduler_stopped")
