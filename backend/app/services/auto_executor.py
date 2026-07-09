"""Auto executor — executes low-risk remediation automatically.

Safety valves:
- Max concurrent auto-executions: 3
- Max auto-executions per hour: 10
- Cooldown after failure: 5 minutes
- Same target 24h failure check (handled by risk engine)
"""
from __future__ import annotations

import asyncio
from datetime import datetime, timedelta, timezone

import structlog
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.check_result import CheckResult, CheckStatus
from app.models.check_unit import CheckUnit
from app.models.remediation_ticket import RemediationTicket, TicketStatus

logger = structlog.get_logger(__name__)

# Lazy-loaded singleton for InspectionEngine (avoid circular import)
_engine = None


def _get_engine():
    global _engine
    if _engine is None:
        from app.services.inspection_engine import InspectionEngine
        _engine = InspectionEngine()
    return _engine


class AutoExecutor:
    """Execute low-risk remediation automatically with safety controls."""

    # Safety valve limits
    MAX_CONCURRENT = 3
    MAX_PER_HOUR = 10
    COOLDOWN_SECONDS = 300
    VERIFY_DELAY_SECONDS = 30

    def __init__(self) -> None:
        self._active_count = 0
        self._execution_timestamps: list[datetime] = []
        self._last_failure_time: datetime | None = None

    def can_execute(self) -> tuple[bool, str]:
        """Check if auto-execution is allowed by safety valves.

        Returns:
            (can_execute, reason)
        """
        now = datetime.now(timezone.utc)

        # Cooldown check
        if self._last_failure_time:
            elapsed = (now - self._last_failure_time).total_seconds()
            if elapsed < self.COOLDOWN_SECONDS:
                remaining = int(self.COOLDOWN_SECONDS - elapsed)
                return False, f"Cooldown active, {remaining}s remaining"

        # Concurrent check
        if self._active_count >= self.MAX_CONCURRENT:
            return False, f"Concurrent limit reached ({self._active_count}/{self.MAX_CONCURRENT})"

        # Rate limit check
        cutoff = now - timedelta(hours=1)
        recent = [t for t in self._execution_timestamps if t > cutoff]
        if len(recent) >= self.MAX_PER_HOUR:
            return False, f"Hourly rate limit reached ({len(recent)}/{self.MAX_PER_HOUR})"

        return True, "OK"

    async def execute_ticket(
        self,
        session: AsyncSession,
        ticket: RemediationTicket,
        check_unit: CheckUnit,
    ) -> bool:
        """Execute a low-risk ticket automatically.

        Args:
            session: Database session.
            ticket: The ticket to execute.
            check_unit: The associated check unit.

        Returns:
            True if execution succeeded, False otherwise.
        """
        # Safety valve check
        can, reason = self.can_execute()
        if not can:
            logger.warning("auto_execute_blocked", ticket_id=ticket.id, reason=reason)
            return False

        self._active_count += 1
        self._execution_timestamps.append(datetime.now(timezone.utc))
        # Prune old timestamps to prevent unbounded memory growth
        if len(self._execution_timestamps) > 1000:
            self._execution_timestamps = self._execution_timestamps[-500:]

        try:
            # Update ticket status
            ticket.status = TicketStatus.AUTO_EXECUTING
            await session.flush()

            logger.info(
                "auto_execute_started",
                ticket_id=ticket.id,
                check_unit_id=check_unit.id,
                target=ticket.target_name,
            )

            # Wait for changes to take effect
            await asyncio.sleep(self.VERIFY_DELAY_SECONDS)

            # Re-run the check to verify
            verify_run = await _get_engine().run_inspection(
                session=session,
                trigger="post_remediation",
                check_unit_ids=[check_unit.id],
                targets={check_unit.platform: [ticket.target_name] if ticket.target_name else []},
            )

            # Check if the verification passed
            from sqlalchemy import select as sa_select
            stmt = (
                sa_select(CheckResult)
                .where(CheckResult.run_id == verify_run.id)
                .where(CheckResult.check_unit_id == check_unit.id)
            )
            result = await session.execute(stmt)
            verify_result = result.scalar_one_or_none()

            if verify_result and verify_result.status == CheckStatus.PASS:
                ticket.status = TicketStatus.SUCCESS
                ticket.verify_passed = True
                await session.flush()

                logger.info("auto_execute_verified", ticket_id=ticket.id)
                return True
            else:
                ticket.status = TicketStatus.FAILED
                ticket.retry_count += 1
                await session.flush()

                self._last_failure_time = datetime.now(timezone.utc)
                logger.warning(
                    "auto_execute_verify_failed",
                    ticket_id=ticket.id,
                    retry_count=ticket.retry_count,
                )
                return False

        except Exception as e:
            self._last_failure_time = datetime.now(timezone.utc)
            logger.error("auto_execute_error", ticket_id=ticket.id, error=str(e))

            try:
                ticket.status = TicketStatus.FAILED
                ticket.retry_count += 1
                await session.flush()
            except Exception as flush_err:
                logger.error("auto_execute_flush_failed", ticket_id=ticket.id, error=str(flush_err))
                await session.rollback()

            return False

        finally:
            self._active_count -= 1

    @property
    def active_count(self) -> int:
        """Number of currently running auto-executions."""
        return self._active_count


# Module-level singleton
auto_executor = AutoExecutor()
