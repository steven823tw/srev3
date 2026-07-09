"""Ticket service — generates and manages remediation tickets.

Tickets are auto-generated from check results that are not 'pass'.
Ticket lifecycle:
- low risk: open → auto_executing → success/failed → verified → closed
- medium risk: open → pending_approval → approved → executing → success/failed → verified → closed
- high risk: open → assigned → in_progress → resolved → verified → closed
"""
from __future__ import annotations

import uuid

import structlog
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.exceptions import ConflictException, NotFoundException
from app.models.check_result import CheckResult
from app.models.check_unit import CheckUnit
from app.models.remediation_ticket import RemediationTicket, TicketStatus

logger = structlog.get_logger(__name__)


class TicketService:
    """Generate and manage remediation tickets."""

    async def generate_ticket(
        self,
        session: AsyncSession,
        check_result: CheckResult,
        check_unit: CheckUnit,
        risk_level: str,
        remediation_type: str,
    ) -> RemediationTicket:
        """Generate a ticket from a failed check result.

        Args:
            session: Database session.
            check_result: The failed check result.
            check_unit: The check unit definition.
            risk_level: Assessed risk level (low/medium/high).
            remediation_type: How to handle (auto/confirm/manual).

        Returns:
            The created RemediationTicket.
        """
        ticket_id = str(uuid.uuid4())

        # Determine initial status based on remediation type
        status_map = {
            "auto": TicketStatus.OPEN,  # Will be auto-executed
            "confirm": TicketStatus.PENDING_APPROVAL,
            "manual": TicketStatus.OPEN,
        }

        ticket = RemediationTicket(
            id=ticket_id,
            check_result_id=check_result.id,
            risk_level=risk_level,
            remediation_type=remediation_type,
            category=check_unit.category,
            target_type=check_unit.target_type,
            target_id=check_result.target_name,
            target_name=check_result.target_name,
            platform=check_unit.platform,
            title=f"{check_unit.name}: {check_result.reason or 'Check failed'}",
            description=(
                f"Check: {check_unit.name}\n"
                f"Target: {check_result.target_name}\n"
                f"Status: {check_result.status}\n"
                f"Value: {check_result.parsed_value}\n"
                f"Threshold: warn={check_result.threshold_warn}, crit={check_result.threshold_crit}"
            ),
            recommended_action=check_unit.remediation_description,
            status=status_map.get(remediation_type, TicketStatus.OPEN),
        )

        session.add(ticket)

        # Link check result to ticket
        check_result.ticket_id = ticket_id

        await session.flush()

        logger.info(
            "ticket_generated",
            ticket_id=ticket_id,
            risk_level=risk_level,
            remediation_type=remediation_type,
            check_unit_id=check_unit.id,
            target=check_result.target_name,
        )

        return ticket

    async def approve_ticket(
        self,
        session: AsyncSession,
        ticket_id: str,
        user: str,
    ) -> RemediationTicket:
        """Approve a pending ticket.

        Args:
            session: Database session.
            ticket_id: The ticket to approve.
            user: The user approving.

        Returns:
            The updated ticket.

        Raises:
            NotFoundException: If ticket not found.
            ConflictException: If ticket is not pending approval.
        """
        ticket = await self._get_ticket(session, ticket_id)

        if ticket.status != TicketStatus.PENDING_APPROVAL:
            raise ConflictException(
                f"Cannot approve ticket in '{ticket.status}' status. "
                f"Only 'pending_approval' tickets can be approved."
            )

        ticket.status = TicketStatus.APPROVED
        ticket.approved_by = user
        await session.flush()

        logger.info("ticket_approved", ticket_id=ticket_id, user=user)
        return ticket

    async def reject_ticket(
        self,
        session: AsyncSession,
        ticket_id: str,
        user: str,
    ) -> RemediationTicket:
        """Reject a pending ticket.

        Args:
            session: Database session.
            ticket_id: The ticket to reject.
            user: The user rejecting.

        Returns:
            The updated ticket.
        """
        ticket = await self._get_ticket(session, ticket_id)

        if ticket.status != TicketStatus.PENDING_APPROVAL:
            raise ConflictException(
                f"Cannot reject ticket in '{ticket.status}' status. "
                f"Only 'pending_approval' tickets can be rejected."
            )

        ticket.status = TicketStatus.CLOSED
        await session.flush()

        logger.info("ticket_rejected", ticket_id=ticket_id, user=user)
        return ticket

    async def close_ticket(
        self,
        session: AsyncSession,
        ticket_id: str,
        verify_passed: bool = True,
    ) -> RemediationTicket:
        """Close a ticket after verification.

        Args:
            session: Database session.
            ticket_id: The ticket to close.
            verify_passed: Whether verification passed.

        Returns:
            The updated ticket.

        Raises:
            ConflictException: If ticket is already closed.
        """
        ticket = await self._get_ticket(session, ticket_id)
        if ticket.status == TicketStatus.CLOSED:
            raise ConflictException(
                f"Cannot close ticket in '{ticket.status}' status. "
                f"Ticket is already closed."
            )
        ticket.status = TicketStatus.CLOSED
        ticket.verify_passed = verify_passed
        await session.flush()

        logger.info("ticket_closed", ticket_id=ticket_id, verify_passed=verify_passed)
        return ticket

    async def list_tickets(
        self,
        session: AsyncSession,
        status: str | None = None,
        risk_level: str | None = None,
        platform: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[list[RemediationTicket], int]:
        """List tickets with optional filtering."""
        stmt = select(RemediationTicket).order_by(RemediationTicket.created_at.desc())
        count_stmt = select(RemediationTicket)

        if status:
            stmt = stmt.where(RemediationTicket.status == status)
            count_stmt = count_stmt.where(RemediationTicket.status == status)
        if risk_level:
            stmt = stmt.where(RemediationTicket.risk_level == risk_level)
            count_stmt = count_stmt.where(RemediationTicket.risk_level == risk_level)
        if platform:
            stmt = stmt.where(RemediationTicket.platform == platform)
            count_stmt = count_stmt.where(RemediationTicket.platform == platform)

        stmt = stmt.limit(limit).offset(offset)

        result = await session.execute(stmt)
        tickets = list(result.scalars().all())

        # Use count_stmt (with filters) for accurate total
        from sqlalchemy import func
        count_result = await session.execute(
            select(func.count()).select_from(count_stmt.subquery())
        )
        total = count_result.scalar() or 0

        return tickets, total

    async def _get_ticket(self, session: AsyncSession, ticket_id: str) -> RemediationTicket:
        """Get a ticket by ID or raise NotFoundException."""
        stmt = select(RemediationTicket).where(RemediationTicket.id == ticket_id)
        result = await session.execute(stmt)
        ticket = result.scalar_one_or_none()

        if ticket is None:
            raise NotFoundException("Ticket", ticket_id)

        return ticket
