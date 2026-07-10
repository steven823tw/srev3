"""HST Engine — orchestrates HST health checks execution.

Connects to vSphere, discovers targets, runs checks, and stores results.
"""
from __future__ import annotations

import asyncio
import uuid
from datetime import datetime, timezone
from typing import Any

import structlog
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.hst_checks import auto_discover, list_checks
from app.hst_checks.base import CheckResult, CheckStatus
from app.models.check_result import CheckResult as CheckResultModel
from app.models.check_unit import CheckUnit
from app.models.inspection_run import InspectionRun, RunStatus

logger = structlog.get_logger(__name__)

# Platform type to target type mapping
TARGET_TYPES = {
    "esxi": "host",
    "vm": "vm",
    "datastore": "datastore",
    "cluster": "cluster",
}


class HstEngine:
    """Executes HST health checks against vSphere infrastructure."""

    def __init__(self) -> None:
        # Ensure all checks are registered
        auto_discover()

    async def run_all_checks(
        self,
        session: AsyncSession,
        si: Any,
        platform_name: str = "vSphere",
    ) -> dict[str, Any]:
        """Run all HST checks against the connected vSphere.

        Args:
            session: Database session for storing results.
            si: pyVmomi ServiceInstance (already connected).
            platform_name: Name for the inspection run.

        Returns:
            Summary dict with run_id, totals, results.
        """
        from pyVmomi import vim

        run_id = str(uuid.uuid4())
        started_at = datetime.now(timezone.utc)

        # Create inspection run
        run = InspectionRun(
            id=run_id,
            trigger="hst-manual",
            platform=platform_name,
            status=RunStatus.RUNNING,
            started_at=started_at,
        )
        session.add(run)
        await session.flush()

        logger.info("hst_run_started", run_id=run_id, platform=platform_name)

        # Discover targets
        targets = self._discover_targets(si)
        logger.info("hst_targets_discovered", counts={k: len(v) for k, v in targets.items()})

        # Run checks
        total = 0
        passed = 0
        warnings = 0
        criticals = 0
        errors = 0
        results = []

        checks = list_checks()
        for check in checks:
            target_type = TARGET_TYPES.get(check.category, "vm")
            target_names = targets.get(target_type, [])

            for target_name in target_names:
                total += 1
                result = await check.safe_execute(si, target_name)

                # Store result
                db_result = CheckResultModel(
                    id=str(uuid.uuid4()),
                    run_id=run_id,
                    check_unit_id=check.check_id,
                    target_name=target_name,
                    target_type=target_type,
                    status=result.status.value,
                    reason=result.reason,
                    raw_value={
                        "actual": str(result.actual_value) if result.actual_value is not None else None,
                        "expected": str(result.expected_value) if result.expected_value is not None else None,
                        "fix": result.fix_suggestion,
                    },
                    parsed_value=None,
                    duration_ms=result.duration_ms,
                )
                session.add(db_result)
                results.append(result)

                # Tally
                if result.status == CheckStatus.PASS:
                    passed += 1
                elif result.status == CheckStatus.WARNING:
                    warnings += 1
                elif result.status == CheckStatus.CRITICAL:
                    criticals += 1
                elif result.status == CheckStatus.ERROR:
                    errors += 1

        # Calculate health score
        scored = total - errors
        health_score = round((passed / scored * 100) if scored > 0 else 0, 1)

        # Update run
        run.status = RunStatus.COMPLETED
        run.total_checks = total
        run.passed = passed
        run.warnings = warnings
        run.criticals = criticals
        run.errors = errors
        run.health_score = health_score
        run.finished_at = datetime.now(timezone.utc)
        await session.commit()

        logger.info(
            "hst_run_completed",
            run_id=run_id,
            total=total, passed=passed, warnings=warnings,
            criticals=criticals, errors=errors, health_score=health_score,
        )

        return {
            "run_id": run_id,
            "total": total,
            "passed": passed,
            "warnings": warnings,
            "criticals": criticals,
            "errors": errors,
            "health_score": health_score,
            "status": "completed",
            "started_at": started_at.isoformat(),
            "finished_at": run.finished_at.isoformat(),
        }

    def _discover_targets(self, si: Any) -> dict[str, list[str]]:
        """Discover all targets from vSphere inventory."""
        from pyVmomi import vim

        targets: dict[str, list[str]] = {
            "host": [],
            "vm": [],
            "datastore": [],
            "cluster": [],
        }

        # Hosts
        container = si.content.viewManager.CreateContainerView(
            si.content.rootFolder, [vim.HostSystem], True
        )
        for host in container.view:
            targets["host"].append(host.name)

        # VMs
        container = si.content.viewManager.CreateContainerView(
            si.content.rootFolder, [vim.VirtualMachine], True
        )
        for vm in container.view:
            targets["vm"].append(vm.name)

        # Datastores
        container = si.content.viewManager.CreateContainerView(
            si.content.rootFolder, [vim.Datastore], True
        )
        for ds in container.view:
            targets["datastore"].append(ds.name)

        # Clusters
        container = si.content.viewManager.CreateContainerView(
            si.content.rootFolder, [vim.ClusterComputeResource], True
        )
        for cluster in container.view:
            targets["cluster"].append(cluster.name)

        return targets


# Singleton
_hst_engine: HstEngine | None = None


def get_hst_engine() -> HstEngine:
    global _hst_engine
    if _hst_engine is None:
        _hst_engine = HstEngine()
    return _hst_engine
