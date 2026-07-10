"""Inspection engine — orchestrates the full inspection pipeline.

Pipeline: collect → analyse → risk assess → generate ticket → auto-execute → verify

This is the core engine that:
1. Loads enabled CheckUnits
2. Groups them by platform
3. Executes collectors against targets
4. Runs analysers on collected data
5. Assesses risk levels
6. Generates remediation tickets
7. Triggers auto-execution for low-risk tickets
8. Stores all results
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone

import structlog
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.analyzers.base import AnalysisResult
from app.analyzers.factory import get_analyzer
from app.collectors.base import CollectResult
from app.collectors.factory import get_collector
from app.models.asset import Asset
from app.models.check_result import CheckResult, CheckStatus
from app.models.check_unit import CheckUnit
from app.models.inspection_run import InspectionRun, RunStatus

logger = structlog.get_logger(__name__)

# Lazy-loaded singletons (avoid circular import with auto_executor)
_risk_engine = None
_ticket_service = None
_auto_executor = None


def _get_risk_engine():
    global _risk_engine
    if _risk_engine is None:
        from app.services.risk_engine import RiskEngine
        _risk_engine = RiskEngine()
    return _risk_engine


def _get_ticket_service():
    global _ticket_service
    if _ticket_service is None:
        from app.services.ticket_service import TicketService
        _ticket_service = TicketService()
    return _ticket_service


def _get_auto_executor():
    global _auto_executor
    if _auto_executor is None:
        from app.services.auto_executor import AutoExecutor
        _auto_executor = AutoExecutor()
    return _auto_executor

# Platform enum value → CheckUnit.platform mapping
# Asset.Platform uses title-case ("vSphere"), CheckUnit uses lowercase ("vmware")
PLATFORM_MAP = {
    "vsphere": "vmware",
    "openstack": "openstack",
    "kubernetes": "kubernetes",
    "physical": "physical",
    "other": "other",
}


class InspectionEngine:
    """Orchestrates the full inspection pipeline."""

    async def run_inspection(
        self,
        session: AsyncSession,
        trigger: str = "manual",
        platform: str | None = None,
        check_unit_ids: list[str] | None = None,
        targets: dict[str, list[str]] | None = None,
    ) -> InspectionRun:
        """Execute a full inspection run with full pipeline.

        Pipeline: collect → analyse → risk assess → ticket → auto-execute
        """
        run_id = str(uuid.uuid4())
        run = InspectionRun(
            id=run_id,
            trigger=trigger,
            platform=platform,
            status=RunStatus.RUNNING,
            started_at=datetime.now(timezone.utc),
        )
        session.add(run)
        await session.flush()

        logger.info("inspection_started", run_id=run_id, trigger=trigger, platform=platform)

        # Load check units
        check_units = await self._load_check_units(session, platform, check_unit_ids)
        if not check_units:
            logger.warning("no_check_units_found", run_id=run_id)
            run.status = RunStatus.COMPLETED
            run.finished_at = datetime.now(timezone.utc)
            return run

        # Resolve targets
        if targets is None:
            targets = await self._discover_targets(session, platform)

        # Execute checks
        total = 0
        passed = 0
        warnings = 0
        criticals = 0
        errors = 0
        skipped = 0
        tickets_created = 0

        for cu in check_units:
            platform_targets = targets.get(cu.platform, [])
            for target in platform_targets:
                total += 1
                try:
                    result = await self._execute_check(session, run_id, cu, target)
                except Exception as e:
                    logger.error(
                        "check_execution_unexpected_error",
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

                # --- PIPELINE: risk assessment → ticket generation → auto-execute ---
                if result.status in (CheckStatus.WARNING, CheckStatus.CRITICAL, CheckStatus.ERROR):
                    # Step 1: Risk assessment
                    assessment = await _get_risk_engine().assess(session, cu, result)

                    # Step 2: Generate ticket
                    ticket = await _get_ticket_service().generate_ticket(
                        session, result, cu,
                        risk_level=assessment.risk_level,
                        remediation_type=assessment.remediation_type,
                    )
                    tickets_created += 1

                    # Step 3: Auto-execute if low risk
                    if assessment.risk_level == "low" and assessment.remediation_type == "auto":
                        success = await _get_auto_executor().execute_ticket(session, ticket, cu)
                        if success:
                            passed += 1  # Count as passed after auto-fix
                            if result.status == CheckStatus.CRITICAL:
                                criticals = max(0, criticals - 1)
                            elif result.status == CheckStatus.WARNING:
                                warnings = max(0, warnings - 1)

        # Compute health score (exclude skipped from denominator)
        scored = total - skipped
        health_score = round((passed / scored * 100) if scored > 0 else 0, 1)

        # Update run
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
            "inspection_completed",
            run_id=run_id,
            total=total,
            passed=passed,
            warnings=warnings,
            criticals=criticals,
            errors=errors,
            tickets_created=tickets_created,
            health_score=health_score,
        )

        # Prometheus metrics
        try:
            from app.core.metrics import (
                SRE_INSPECTION_TOTAL, SRE_INSPECTION_DURATION,
                SRE_HEALTH_SCORE, METRICS_AVAILABLE,
            )
            if METRICS_AVAILABLE:
                duration = (run.finished_at - run.started_at).total_seconds()
                SRE_INSPECTION_TOTAL.labels(
                    platform=platform or "all", status="completed"
                ).inc()
                SRE_INSPECTION_DURATION.labels(
                    platform=platform or "all"
                ).observe(duration)
                SRE_HEALTH_SCORE.labels(platform=platform or "all").set(health_score)
        except Exception:
            pass  # Metrics are non-critical

        return run

    async def _load_check_units(
        self,
        session: AsyncSession,
        platform: str | None,
        check_unit_ids: list[str] | None,
    ) -> list[CheckUnit]:
        """Load enabled check units, optionally filtered."""
        stmt = select(CheckUnit).where(CheckUnit.enabled.is_(True))

        if platform:
            stmt = stmt.where(CheckUnit.platform == platform)
        if check_unit_ids:
            stmt = stmt.where(CheckUnit.id.in_(check_unit_ids))

        stmt = stmt.order_by(CheckUnit.priority)
        result = await session.execute(stmt)
        return list(result.scalars().all())

    async def _discover_targets(
        self,
        session: AsyncSession,
        platform: str | None,
    ) -> dict[str, list[str]]:
        """Discover targets from the assets table.

        Maps Asset.Platform enum values to CheckUnit.platform values
        using PLATFORM_MAP (e.g. 'vSphere' → 'vmware').
        """
        stmt = select(Asset)
        if platform:
            stmt = stmt.where(Asset.platform == platform)

        result = await session.execute(stmt)
        assets = result.scalars().all()

        targets: dict[str, list[str]] = {}
        for asset in assets:
            # Map Platform enum to CheckUnit platform string
            raw_platform = asset.platform.value if asset.platform else "Other"
            platform_key = PLATFORM_MAP.get(raw_platform.lower(), raw_platform.lower())
            if platform_key not in targets:
                targets[platform_key] = []
            targets[platform_key].append(asset.name)

        return targets

    async def _execute_check(
        self,
        session: AsyncSession,
        run_id: str,
        check_unit: CheckUnit,
        target: str,
    ) -> CheckResult:
        """Execute a single check unit against a single target."""
        result_id = str(uuid.uuid4())
        start_time = datetime.now(timezone.utc)

        # Check dependencies
        if check_unit.depends_on:
            dep_failed = await self._check_dependencies(session, run_id, check_unit.depends_on, target)
            if dep_failed:
                return CheckResult(
                    id=result_id,
                    run_id=run_id,
                    check_unit_id=check_unit.id,
                    target_name=target,
                    status=CheckStatus.SKIPPED,
                    skipped=True,
                    skip_reason=f"Dependency check failed: {dep_failed}",
                    duration_ms=0,
                )

        # Collect
        collect_result = await self._collect(check_unit, target)

        if not collect_result.success:
            duration_ms = int((datetime.now(timezone.utc) - start_time).total_seconds() * 1000)
            return CheckResult(
                id=result_id,
                run_id=run_id,
                check_unit_id=check_unit.id,
                target_name=target,
                status=CheckStatus.ERROR,
                reason=f"Collection failed: {collect_result.error}",
                duration_ms=duration_ms,
            )

        # Analyse
        analysis = self._analyse(check_unit, collect_result.raw_value)

        duration_ms = int((datetime.now(timezone.utc) - start_time).total_seconds() * 1000)

        # Map analysis status string to CheckStatus enum
        status_map = {
            "pass": CheckStatus.PASS,
            "warning": CheckStatus.WARNING,
            "critical": CheckStatus.CRITICAL,
            "error": CheckStatus.ERROR,
        }
        check_status = status_map.get(analysis.status, CheckStatus.ERROR)

        return CheckResult(
            id=result_id,
            run_id=run_id,
            check_unit_id=check_unit.id,
            target_name=target,
            # R7 fix: preserve original type (int/float/dict/str) instead of
            # forcing everything through str() which loses precision and
            # confuses the frontend renderer.
            raw_value=(
                collect_result.raw_value
                if isinstance(collect_result.raw_value, dict)
                else {"value": collect_result.raw_value}
            ),
            parsed_value=analysis.parsed_value,
            status=check_status,
            reason=analysis.reason,
            threshold_warn=analysis.threshold_warn,
            threshold_crit=analysis.threshold_crit,
            duration_ms=duration_ms,
        )

    async def _collect(self, check_unit: CheckUnit, target: str) -> CollectResult:
        """Execute the collector for a check unit."""
        try:
            collector = get_collector(check_unit.collector_type)
            args = check_unit.collector_args_schema or {}
            # Extract default values from args_schema
            resolved_args = {}
            if isinstance(args, dict):
                for key, spec in args.items():
                    if isinstance(spec, dict) and "default" in spec:
                        resolved_args[key] = spec["default"]

            return await collector.collect(
                target=target,
                cmd=check_unit.collector_cmd,
                args=resolved_args if resolved_args else None,
            )
        except Exception as e:
            logger.error(
                "collector_error",
                check_unit_id=check_unit.id,
                target=target,
                error=str(e),
            )
            return CollectResult(success=False, error=str(e))

    def _analyse(self, check_unit: CheckUnit, raw_value: object) -> AnalysisResult:
        """Run the analyzer on collected data."""
        try:
            analyzer = get_analyzer(check_unit.analyzer_type)
            config = check_unit.threshold_config or {}
            # Include expected_values for enum analyzer
            if check_unit.expected_values:
                config["expected_values"] = check_unit.expected_values
            return analyzer.analyse(raw_value, config)
        except Exception as e:
            logger.error(
                "analyzer_error",
                check_unit_id=check_unit.id,
                error=str(e),
            )
            return AnalysisResult(
                status="error",
                reason=f"Analysis failed: {e}",
            )

    async def _check_dependencies(
        self,
        session: AsyncSession,
        run_id: str,
        depends_on: list[str],
        target: str,
    ) -> str | None:
        """Check if dependency checks have passed for this target.

        Returns:
            None if all dependencies passed, or the failed dependency ID.
        """
        for dep_id in depends_on:
            stmt = (
                select(CheckResult)
                .where(CheckResult.run_id == run_id)
                .where(CheckResult.check_unit_id == dep_id)
                .where(CheckResult.target_name == target)
            )
            result = await session.execute(stmt)
            dep_result = result.scalar_one_or_none()

            if dep_result is None:
                return dep_id  # Not yet checked
            if dep_result.status not in (CheckStatus.PASS, CheckStatus.SKIPPED):
                return dep_id  # Failed

        return None
