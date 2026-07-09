"""Risk engine — evaluates risk levels for check results.

Three-tier risk assessment:
- low: auto-execute (no human intervention)
- medium: confirm then execute (Chat confirmation card)
- high: manual ticket (human must handle)

Hard-escalation rules override the base assessment:
- Target tagged core-db/payment-service → force high
- Operation type is config change → force medium
- Same target had failure in last 24h → force high
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

import structlog
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.check_result import CheckResult, CheckStatus
from app.models.check_unit import CheckUnit

logger = structlog.get_logger(__name__)

# Asset tags that force high risk
FORCE_HIGH_TAGS = {"core-db", "payment-service", "auth-service", "dns-primary", "lb-primary"}

# Categories that force at least medium risk
FORCE_MEDIUM_CATEGORIES = {"security", "config"}


@dataclass
class RiskAssessment:
    """Result of risk evaluation."""
    risk_level: str  # low / medium / high
    reason: str
    remediation_type: str  # auto / confirm / manual


class RiskEngine:
    """Evaluate risk levels for check results."""

    async def assess(
        self,
        session: AsyncSession,
        check_unit: CheckUnit,
        check_result: CheckResult,
        asset_tags: list[str] | None = None,
    ) -> RiskAssessment:
        """Assess the risk level for a check result.

        Args:
            session: Database session for history queries.
            check_unit: The check unit definition.
            check_result: The check result to assess.
            asset_tags: Optional tags from the target asset.

        Returns:
            RiskAssessment with risk level, reason, and remediation type.
        """
        base_level = check_unit.risk_level or "low"
        base_reason = f"Base risk from check unit: {base_level}"

        # Hard-escalation: asset tags
        if asset_tags:
            high_tags = set(asset_tags) & FORCE_HIGH_TAGS
            if high_tags:
                return RiskAssessment(
                    risk_level="high",
                    reason=f"Target tagged with critical asset: {', '.join(high_tags)}",
                    remediation_type="manual",
                )

        # Hard-escalation: category
        if check_unit.category in FORCE_MEDIUM_CATEGORIES and base_level == "low":
            base_level = "medium"
            base_reason = f"Category '{check_unit.category}' forces minimum medium"

        # Hard-escalation: recent failure on same target
        if check_result.target_name:
            has_recent_failure = await self._check_recent_failure(
                session, check_unit.id, check_result.target_name
            )
            if has_recent_failure:
                return RiskAssessment(
                    risk_level="high",
                    reason="Same target had failure in last 24h",
                    remediation_type="manual",
                )

        # Determine remediation type from risk level
        remediation_map = {
            "low": check_unit.remediation_type or "auto",
            "medium": "confirm",
            "high": "manual",
        }

        return RiskAssessment(
            risk_level=base_level,
            reason=base_reason,
            remediation_type=remediation_map.get(base_level, "manual"),
        )

    async def _check_recent_failure(
        self,
        session: AsyncSession,
        check_unit_id: str,
        target_name: str,
    ) -> bool:
        """Check if there was a failed check on the same target in last 24h."""
        cutoff = datetime.now(timezone.utc) - timedelta(hours=24)

        stmt = (
            select(func.count())
            .select_from(CheckResult)
            .where(CheckResult.check_unit_id == check_unit_id)
            .where(CheckResult.target_name == target_name)
            .where(CheckResult.status.in_([CheckStatus.CRITICAL, CheckStatus.ERROR]))
            .where(CheckResult.created_at >= cutoff)
        )

        result = await session.execute(stmt)
        count = result.scalar() or 0
        return count > 0
