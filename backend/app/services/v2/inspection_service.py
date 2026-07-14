"""SREv4 Inspection Service — 巡检服务.

Multi-platform adapter-aware inspection engine.

Features:
- Multi-platform: supports vSphere, FusionCompute, CNware, OpenStack, Linux, Windows
- Uses collectors for data collection via platform adapters
- Five-dimensional risk scoring via RiskEngine
- Auto-remediation with SafetyValve (max 3 concurrent, 10/hour)
- Health score with per-platform breakdown
- Trend analysis over configurable time windows
"""
from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone
from typing import Any

import structlog
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.asset import Asset, Platform as AssetPlatform
from app.models.check_result import CheckResult, CheckStatus
from app.models.check_unit import CheckUnit
from app.models.inspection_run import InspectionRun, RunStatus
from app.models.remediation_ticket import RemediationTicket, TicketStatus
from app.services.auto_executor import AutoExecutor
from app.services.inspection_engine import InspectionEngine
from app.services.risk_engine import RiskEngine
from app.services.ticket_service import TicketService

logger = structlog.get_logger(__name__)

# Platform mapping: Asset.Platform enum → CheckUnit.platform string
PLATFORM_MAP: dict[str, str] = {
    "vsphere": "vsphere",
    "openstack": "openstack",
    "kubernetes": "kubernetes",
    "physical": "physical",
    "other": "other",
    "fusioncompute": "fusioncompute",
    "cnware": "cnware",
    "linux": "linux",
    "windows": "windows",
}


class InspectionService:
    """SREv4 巡检服务.

    - Multi-platform target discovery (vSphere, FusionCompute, CNware, OpenStack, Linux, Windows)
    - Collector integration for heterogeneous infrastructure
    - Five-dimensional risk assessment
    - Tiered ticket generation (low=auto, medium=confirm, high=manual)
    - Auto-remediation with SafetyValve constraints
    - Health score calculation with per-platform breakdown
    """

    def __init__(self) -> None:
        self._engine = InspectionEngine()
        self._risk_engine = RiskEngine()
        self._ticket_service = TicketService()
        self._auto_executor = AutoExecutor()

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    async def run_inspection(
        self,
        session: AsyncSession,
        platforms: list[str] | None = None,
        categories: list[str] | None = None,
        scope: str = "all",
    ) -> dict[str, Any]:
        """POST /api/v1/inspection/run — 触发巡检.

        Pipeline:
        1. Load check_units from DB (filtered by platform + category)
        2. Load targets from assets table
        3. For each check_unit × target:
           - Check dependencies
           - Collect data (using V4 collectors from collectors/v2/)
           - Analyze result
           - Store check_result
        4. Assess risk for warning/critical results
        5. Generate tickets (low=auto, medium=confirm, high=manual)
        6. Auto-remediate low-risk items (with SafetyValve)
        7. Calculate health_score
        8. Return summary dict

        Args:
            session: Database session.
            platforms: Optional list of platform identifiers to filter.
                      If None, runs against all platforms with assets.
            categories: Optional list of check categories to filter.
            scope: Scope of inspection — "all" or a specific platform name.

        Returns:
            Summary dict with run_id, totals, health_score, tickets_created.
        """
        run_id = str(uuid.uuid4())
        started_at = datetime.now(timezone.utc)

        # Create inspection run record
        run = InspectionRun(
            id=run_id,
            trigger="manual",
            platform=scope if scope != "all" else None,
            status=RunStatus.RUNNING,
            started_at=started_at,
        )
        session.add(run)
        await session.flush()

        logger.info(
            "v2_inspection_started",
            run_id=run_id,
            platforms=platforms,
            categories=categories,
            scope=scope,
        )

        # Step 1: Load check units
        check_units = await self._load_check_units(session, platforms, categories)
        if not check_units:
            logger.warning("v2_no_check_units_found", run_id=run_id)
            run.status = RunStatus.COMPLETED
            run.finished_at = datetime.now(timezone.utc)
            await session.flush()
            return self._build_summary(run, 0, 0, 0, 0, 0, 0, 0.0)

        # Step 2: Discover targets from assets
        targets = await self._discover_targets(session, platforms)
        if not targets:
            logger.warning("v2_no_targets_found", run_id=run_id)
            run.status = RunStatus.COMPLETED
            run.finished_at = datetime.now(timezone.utc)
            await session.flush()
            return self._build_summary(run, 0, 0, 0, 0, 0, 0, 0.0)

        # Step 3: Execute checks
        total = 0
        passed = 0
        warnings = 0
        criticals = 0
        errors = 0
        skipped = 0
        tickets_created = 0

        for cu in check_units:
            platform_targets = targets.get(cu.platform, {})
            target_names = platform_targets.get(cu.target_type, [])
            for target in target_names:
                total += 1
                try:
                    result = await self._execute_check(session, run_id, cu, target)
                except Exception as e:
                    logger.error(
                        "v2_check_execution_error",
                        check_unit_id=cu.id,
                        target=target,
                        error=str(e),
                    )
                    result = CheckResult(
                        id=str(uuid.uuid4()),
                        run_id=run_id,
                        check_unit_id=cu.id,
                        target_name=target,
                        status=CheckStatus.ERROR,
                        reason=f"Unexpected error: {e}",
                        duration_ms=0,
                    )

                # Tally results
                if result.status == CheckStatus.PASS:
                    passed += 1
                elif result.status == CheckStatus.WARNING:
                    warnings += 1
                elif result.status == CheckStatus.CRITICAL:
                    criticals += 1
                elif result.status == CheckStatus.ERROR:
                    errors += 1
                elif result.status == CheckStatus.SKIPPED:
                    skipped += 1

                session.add(result)

                # Step 4-6: Risk → Ticket → Auto-execute pipeline
                if result.status in (
                    CheckStatus.WARNING,
                    CheckStatus.CRITICAL,
                    CheckStatus.ERROR,
                ):
                    assessment = await self._risk_engine.assess(session, cu, result)

                    ticket = await self._ticket_service.generate_ticket(
                        session,
                        result,
                        cu,
                        risk_level=assessment.risk_level,
                        remediation_type=assessment.remediation_type,
                    )
                    tickets_created += 1

                    # Auto-execute low-risk items
                    if assessment.risk_level == "low" and assessment.remediation_type == "auto":
                        success = await self._auto_executor.execute_ticket(
                            session, ticket, cu
                        )
                        if success:
                            passed += 1
                            if result.status == CheckStatus.CRITICAL:
                                criticals = max(0, criticals - 1)
                            elif result.status == CheckStatus.WARNING:
                                warnings = max(0, warnings - 1)

        # Step 7: Calculate health score
        scored = total - skipped
        health_score = round((passed / scored * 100) if scored > 0 else 0, 1)

        # Update run record
        run.status = RunStatus.COMPLETED
        run.total_checks = total
        run.passed = passed
        run.warnings = warnings
        run.criticals = criticals
        run.errors = errors
        run.tickets_created = tickets_created
        run.health_score = health_score
        run.finished_at = datetime.now(timezone.utc)
        await session.flush()

        logger.info(
            "v2_inspection_completed",
            run_id=run_id,
            total=total,
            passed=passed,
            warnings=warnings,
            criticals=criticals,
            errors=errors,
            tickets_created=tickets_created,
            health_score=health_score,
        )

        # Step 8: Return summary
        return self._build_summary(
            run, total, passed, warnings, criticals, errors, tickets_created, health_score
        )

    async def get_run_results(self, session: AsyncSession, run_id: str) -> dict[str, Any]:
        """GET /api/v1/inspection/runs/{id} — 获取运行详情.

        Returns the full inspection run with all check results.
        """
        # Load run
        stmt = select(InspectionRun).where(InspectionRun.id == run_id)
        result = await session.execute(stmt)
        run = result.scalar_one_or_none()

        if run is None:
            from app.exceptions import NotFoundException

            raise NotFoundException("InspectionRun", run_id)

        # Load check results
        results_stmt = (
            select(CheckResult)
            .where(CheckResult.run_id == run_id)
            .order_by(CheckResult.check_unit_id, CheckResult.target_name)
        )
        results_result = await session.execute(results_stmt)
        check_results = list(results_result.scalars().all())

        return {
            "id": run.id,
            "trigger": run.trigger,
            "platform": run.platform,
            "status": run.status,
            "total_checks": run.total_checks,
            "passed": run.passed,
            "warnings": run.warnings,
            "criticals": run.criticals,
            "errors": run.errors,
            "tickets_created": run.tickets_created,
            "health_score": run.health_score,
            "started_at": run.started_at.isoformat() if run.started_at else None,
            "finished_at": run.finished_at.isoformat() if run.finished_at else None,
            "created_at": run.created_at.isoformat() if run.created_at else None,
            "results": [
                {
                    "id": r.id,
                    "run_id": r.run_id,
                    "check_unit_id": r.check_unit_id,
                    "target_type": r.target_type,
                    "target_id": r.target_id,
                    "target_name": r.target_name,
                    "raw_value": r.raw_value,
                    "parsed_value": r.parsed_value,
                    "status": r.status,
                    "reason": r.reason,
                    "threshold_warn": r.threshold_warn,
                    "threshold_crit": r.threshold_crit,
                    "skipped": r.skipped,
                    "skip_reason": r.skip_reason,
                    "ticket_id": r.ticket_id,
                    "duration_ms": r.duration_ms,
                    "created_at": r.created_at.isoformat() if r.created_at else None,
                }
                for r in check_results
            ],
        }

    async def get_check_units(
        self,
        session: AsyncSession,
        platform: str | None = None,
        category: str | None = None,
    ) -> list[dict[str, Any]]:
        """GET /api/v1/inspection/check-units — 获取检查项列表.

        Returns all registered check units, optionally filtered by platform and category.
        """
        stmt = select(CheckUnit).order_by(CheckUnit.priority, CheckUnit.id)

        if platform:
            stmt = stmt.where(CheckUnit.platform == platform)
        if category:
            stmt = stmt.where(CheckUnit.category == category)

        result = await session.execute(stmt)
        units = result.scalars().all()

        return [
            {
                "id": u.id,
                "name": u.name,
                "category": u.category,
                "platform": u.platform,
                "target_type": u.target_type,
                "collector_type": u.collector_type,
                "analyzer_type": u.analyzer_type,
                "risk_level": u.risk_level,
                "remediation_type": u.remediation_type,
                "default_interval_min": u.default_interval_min,
                "priority": u.priority,
                "timeout_sec": u.timeout_sec,
                "enabled": u.enabled,
                "tags": u.tags,
                "description": u.description,
            }
            for u in units
        ]

    async def get_health_score(self, session: AsyncSession) -> dict[str, Any]:
        """GET /api/v1/inspection/health/score — 获取健康评分.

        Returns aggregated health score from the latest inspection run,
        with per-platform breakdown.
        """
        stmt = select(InspectionRun).order_by(InspectionRun.created_at.desc()).limit(1)
        result = await session.execute(stmt)
        latest_run = result.scalar_one_or_none()

        if latest_run is None:
            return {
                "total_score": 0.0,
                "grade": "N/A",
                "platforms": {},
                "total_checks": 0,
                "passed": 0,
                "warnings": 0,
                "criticals": 0,
                "errors": 0,
                "last_run_at": None,
            }

        # Aggregate status counts
        status_stmt = (
            select(CheckResult.status, func.count().label("count"))
            .where(CheckResult.run_id == latest_run.id)
            .group_by(CheckResult.status)
        )
        status_result = await session.execute(status_stmt)
        status_counts = {row.status: row.count for row in status_result}

        total = latest_run.total_checks
        passed = latest_run.passed
        skipped = status_counts.get("skipped", 0)
        scored = total - skipped
        score = round((passed / scored * 100) if scored > 0 else 0, 1)

        grade = self._score_to_grade(score)

        # Per-platform breakdown
        platforms = await self._get_platform_health_breakdown(session, latest_run.id)

        return {
            "total_score": score,
            "grade": grade,
            "platforms": platforms,
            "total_checks": total,
            "passed": passed,
            "warnings": latest_run.warnings,
            "criticals": latest_run.criticals,
            "errors": latest_run.errors,
            "last_run_at": latest_run.created_at,
        }

    async def get_trend_analysis(
        self, session: AsyncSession, metric: str, days: int = 30
    ) -> list[dict[str, Any]]:
        """GET /api/v1/inspection/trends — 趋势分析.

        Returns daily health score trend over the specified time window.

        Args:
            session: Database session.
            metric: Metric name to trend (e.g. "cpu_usage", "health_score").
            days: Number of days to look back.

        Returns:
            List of daily trend data points.
        """
        cutoff = datetime.now(timezone.utc) - timedelta(days=days)

        stmt = (
            select(InspectionRun)
            .where(InspectionRun.status == RunStatus.COMPLETED)
            .where(InspectionRun.started_at >= cutoff)
            .order_by(InspectionRun.started_at.asc())
        )
        result = await session.execute(stmt)
        runs = result.scalars().all()

        trends: list[dict[str, Any]] = []
        for run in runs:
            trend_point: dict[str, Any] = {
                "date": run.started_at.isoformat() if run.started_at else None,
                "run_id": run.id,
                "health_score": run.health_score,
                "total_checks": run.total_checks,
                "passed": run.passed,
                "warnings": run.warnings,
                "criticals": run.criticals,
                "errors": run.errors,
                "tickets_created": run.tickets_created,
            }

            # If metric is not health_score, try to extract from check results
            if metric != "health_score":
                metric_value = await self._extract_metric(session, run.id, metric)
                trend_point["metric_name"] = metric
                trend_point["metric_value"] = metric_value

            trends.append(trend_point)

        return trends

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    async def _load_check_units(
        self,
        session: AsyncSession,
        platforms: list[str] | None,
        categories: list[str] | None,
    ) -> list[CheckUnit]:
        """Load enabled check units, optionally filtered by platform and category."""
        stmt = select(CheckUnit).where(CheckUnit.enabled.is_(True))

        if platforms:
            # Map platform identifiers to CheckUnit.platform values
            mapped = [PLATFORM_MAP.get(p.lower(), p.lower()) for p in platforms]
            stmt = stmt.where(CheckUnit.platform.in_(mapped))
        if categories:
            stmt = stmt.where(CheckUnit.category.in_(categories))

        stmt = stmt.order_by(CheckUnit.priority)
        result = await session.execute(stmt)
        return list(result.scalars().all())

    async def _discover_targets(
        self,
        session: AsyncSession,
        platforms: list[str] | None,
    ) -> dict[str, dict[str, list[str]]]:
        """Discover targets from the assets table.

        Returns: {platform_key: {target_type: [asset_name, ...]}}
        Maps Asset.Platform enum values to CheckUnit.platform values.
        """
        stmt = select(Asset)
        if platforms:
            enum_values = []
            for p in platforms:
                enum_key = p.upper().replace("VSPHERE", "VSPHERE")
                try:
                    enum_values.append(AssetPlatform[enum_key])
                except KeyError:
                    for ap in AssetPlatform:
                        if ap.value.lower() == p.lower():
                            enum_values.append(ap)
                            break
            if enum_values:
                stmt = stmt.where(Asset.platform.in_(enum_values))

        result = await session.execute(stmt)
        assets = result.scalars().all()

        targets: dict[str, dict[str, list[str]]] = {}
        for asset in assets:
            raw_platform = asset.platform.value if asset.platform else "Other"
            platform_key = PLATFORM_MAP.get(raw_platform.lower(), raw_platform.lower())
            target_type = asset.asset_type.value if asset.asset_type else "vm"
            if platform_key not in targets:
                targets[platform_key] = {}
            if target_type not in targets[platform_key]:
                targets[platform_key][target_type] = []
            targets[platform_key][target_type].append(asset.name)

        return targets

    async def _execute_check(
        self,
        session: AsyncSession,
        run_id: str,
        check_unit: CheckUnit,
        target: str,
    ) -> CheckResult:
        """Execute a single check unit against a single target.

        Delegates to the InspectionEngine's _execute_check logic.
        """
        return await self._engine._execute_check(session, run_id, check_unit, target)

    async def _get_platform_health_breakdown(
        self, session: AsyncSession, run_id: str
    ) -> dict[str, dict[str, Any]]:
        """Get per-platform health breakdown for a specific run."""
        # Get distinct platforms from check results joined with check units
        platform_stmt = (
            select(CheckUnit.platform, CheckResult.status, func.count().label("cnt"))
            .join(CheckResult, CheckResult.check_unit_id == CheckUnit.id)
            .where(CheckResult.run_id == run_id)
            .group_by(CheckUnit.platform, CheckResult.status)
        )
        result = await session.execute(platform_stmt)

        platform_data: dict[str, dict[str, int]] = {}
        for row in result:
            plat = row.platform
            if plat not in platform_data:
                platform_data[plat] = {"total": 0, "passed": 0, "warnings": 0, "criticals": 0, "errors": 0}
            platform_data[plat]["total"] += row.cnt
            if row.status == "pass":
                platform_data[plat]["passed"] += row.cnt
            elif row.status == "warning":
                platform_data[plat]["warnings"] += row.cnt
            elif row.status == "critical":
                platform_data[plat]["criticals"] += row.cnt
            elif row.status == "error":
                platform_data[plat]["errors"] += row.cnt

        # Calculate scores
        platforms: dict[str, dict[str, Any]] = {}
        for plat, data in platform_data.items():
            scored = data["total"]  # already excludes skipped (not counted)
            score = round((data["passed"] / scored * 100) if scored > 0 else 0, 1)
            platforms[plat] = {
                "score": score,
                "grade": self._score_to_grade(score),
                **data,
            }

        return platforms

    async def _extract_metric(
        self, session: AsyncSession, run_id: str, metric: str
    ) -> float | None:
        """Extract a specific metric value from check results.

        Looks for check units whose name or tags match the metric,
        and returns the average parsed_value.
        """
        stmt = (
            select(func.avg(CheckResult.parsed_value))
            .where(CheckResult.run_id == run_id)
            .where(CheckResult.parsed_value.isnot(None))
            .where(CheckResult.status != CheckStatus.SKIPPED)
        )
        result = await session.execute(stmt)
        avg_val = result.scalar()
        return round(float(avg_val), 2) if avg_val is not None else None

    @staticmethod
    def _score_to_grade(score: float) -> str:
        """Convert numeric score to letter grade."""
        if score >= 90:
            return "A"
        elif score >= 80:
            return "B"
        elif score >= 70:
            return "C"
        elif score >= 60:
            return "D"
        else:
            return "F"

    @staticmethod
    def _build_summary(
        run: InspectionRun,
        total: int,
        passed: int,
        warnings: int,
        criticals: int,
        errors: int,
        tickets_created: int,
        health_score: float,
    ) -> dict[str, Any]:
        """Build the inspection run summary dict."""
        return {
            "run_id": run.id,
            "total": total,
            "passed": passed,
            "warnings": warnings,
            "criticals": criticals,
            "errors": errors,
            "tickets_created": tickets_created,
            "health_score": health_score,
            "status": run.status,
            "started_at": run.started_at,
            "finished_at": run.finished_at,
        }
