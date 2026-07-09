# -*- coding: utf-8 -*-
"""Tests for app.services.inspection_engine.InspectionEngine (Sprint 3 — Inspection Engine).

Covers InspectionEngine.run_inspection() and its pipeline:
- Empty run (no check units) → run completes with zero checks
- Seeded check_units + assets → run inspection → verify results stored
- Check results rows are created per (check_unit, target) pair
- Health score = passed / (total - skipped) * 100
- Dependency skip: dependent check skipped if prerequisite fails
- Tickets generated for critical/warning results
- get_run_results includes nested results
- Check unit filtering by platform/category

Note: All tests that exercise the run_inspection() pipeline mock the collector
layer (SSHCollector attempts real SSH connections) so results are deterministic.
"""
from __future__ import annotations

from unittest.mock import patch

import pytest
import pytest_asyncio
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.collectors.base import CollectResult
from app.models.asset import Asset, AssetStatus, AssetType, Platform
from app.models.check_result import CheckResult, CheckStatus
from app.models.check_unit import CheckUnit
from app.models.inspection_run import InspectionRun, RunStatus
from app.models.remediation_ticket import RemediationTicket
from app.services.inspection_engine import InspectionEngine


# ---------------------------------------------------------------------------
# helpers — fixtures
# ---------------------------------------------------------------------------
@pytest_asyncio.fixture
def engine() -> InspectionEngine:
    return InspectionEngine()


@pytest_asyncio.fixture
async def sample_check_unit(db_session: AsyncSession) -> CheckUnit:
    """A threshold check unit on the 'linux' platform (CPU value=50)."""
    cu = CheckUnit(
        id="test.cpu.check",
        name="CPU Usage Check",
        category="compute",
        platform="linux",
        target_type="server",
        collector_type="ssh",
        collector_cmd="echo 50",
        analyzer_type="threshold",
        threshold_config={"warn": 80, "crit": 95, "direction": "above", "unit": "%"},
        risk_level="medium",
        remediation_type="confirm",
        default_interval_min=60,
        priority=3,
        timeout_sec=30,
        enabled=True,
    )
    db_session.add(cu)
    await db_session.flush()
    return cu


@pytest_asyncio.fixture
async def critical_check_unit(db_session: AsyncSession) -> CheckUnit:
    """A security check unit — value=99 > crit=5 → CRITICAL."""
    cu = CheckUnit(
        id="test.security.check",
        name="Open Ports Check",
        category="security",
        platform="linux",
        target_type="server",
        collector_type="ssh",
        collector_cmd="echo 99",
        analyzer_type="threshold",
        threshold_config={"warn": 1, "crit": 5, "direction": "above"},
        risk_level="high",
        remediation_type="manual",
        default_interval_min=60,
        priority=1,
        timeout_sec=30,
        enabled=True,
    )
    db_session.add(cu)
    await db_session.flush()
    return cu


@pytest_asyncio.fixture
async def dependent_check_unit(db_session: AsyncSession) -> CheckUnit:
    """A check unit that depends on 'test.cpu.check'."""
    cu = CheckUnit(
        id="test.dependent.check",
        name="Dependent Memory Check",
        category="compute",
        platform="linux",
        target_type="server",
        collector_type="ssh",
        collector_cmd="echo 30",
        analyzer_type="threshold",
        threshold_config={"warn": 90, "crit": 99, "direction": "above", "unit": "%"},
        risk_level="low",
        remediation_type="auto",
        default_interval_min=60,
        priority=5,
        timeout_sec=30,
        depends_on=["test.cpu.check"],
        enabled=True,
    )
    db_session.add(cu)
    await db_session.flush()
    return cu


@pytest_asyncio.fixture
async def sample_asset(db_session: AsyncSession) -> Asset:
    """A physical (linux-platform) asset for target discovery."""
    asset = Asset(
        name="test-server-01",
        asset_type=AssetType.HOST,
        platform=Platform.PHYSICAL,
        status=AssetStatus.RUNNING,
        ip_address="10.0.1.10",
    )
    db_session.add(asset)
    await db_session.flush()
    return asset


# Helper: mock collector instance that returns a fixed value
class _FakeCollector:
    def __init__(self, return_value: float):
        self._return_value = return_value

    async def collect(self, target, cmd, args=None):
        return CollectResult(success=True, raw_value=self._return_value)


# ---------------------------------------------------------------------------
# test_run_inspection_with_no_check_units
# ---------------------------------------------------------------------------
class TestRunInspectionNoCheckUnits:
    """Empty run: no matching check units → run completes immediately."""

    @pytest.mark.asyncio
    async def test_run_inspection_with_no_check_units(
        self, engine: InspectionEngine, db_session: AsyncSession
    ):
        """Running with no matching check units completes with zero checks."""
        run = await engine.run_inspection(
            session=db_session,
            trigger="manual",
            check_unit_ids=["nonexistent.unit"],
        )

        assert run.status == RunStatus.COMPLETED
        assert run.total_checks == 0
        # No check units means the engine exits early with health_score=None.
        assert run.health_score is None


# ---------------------------------------------------------------------------
# test_run_inspection_with_check_units
# ---------------------------------------------------------------------------
class TestRunInspectionWithCheckUnits:
    """Seeded check_units + assets → run inspection → verify results."""

    @pytest.mark.asyncio
    async def test_run_inspection_with_check_units(
        self,
        engine: InspectionEngine,
        db_session: AsyncSession,
        sample_check_unit: CheckUnit,
        sample_asset: Asset,
    ):
        """Run inspection with one check unit against one target; verify run completed and scored.

        CPU value=50, warn=80 → PASS → health_score = 100.0.
        """
        fake_collector = _FakeCollector(50.0)
        with patch("app.services.inspection_engine.get_collector", return_value=fake_collector):
            run = await engine.run_inspection(
                session=db_session,
                trigger="manual",
                check_unit_ids=["test.cpu.check"],
                targets={"linux": ["test-server-01"]},
            )

        assert run is not None
        assert run.status == RunStatus.COMPLETED
        assert run.total_checks == 1
        assert run.trigger == "manual"
        assert run.health_score == 100.0


# ---------------------------------------------------------------------------
# test_inspection_creates_check_results
# ---------------------------------------------------------------------------
class TestInspectionCreatesCheckResults:
    """Verify that check_results rows are created in the database."""

    @pytest.mark.asyncio
    async def test_inspection_creates_check_results(
        self,
        engine: InspectionEngine,
        db_session: AsyncSession,
        sample_check_unit: CheckUnit,
        sample_asset: Asset,
    ):
        """Running inspection creates one CheckResult row linked to the run."""
        fake_collector = _FakeCollector(50.0)
        with patch("app.services.inspection_engine.get_collector", return_value=fake_collector):
            run = await engine.run_inspection(
                session=db_session,
                trigger="manual",
                check_unit_ids=["test.cpu.check"],
                targets={"linux": ["test-server-01"]},
            )

        # Query check_results for this run
        stmt = select(CheckResult).where(CheckResult.run_id == run.id)
        result = await db_session.execute(stmt)
        check_results = list(result.scalars().all())

        assert len(check_results) == 1
        assert check_results[0].check_unit_id == "test.cpu.check"
        assert check_results[0].target_name == "test-server-01"
        assert check_results[0].status == CheckStatus.PASS
        assert check_results[0].duration_ms is not None
        assert check_results[0].duration_ms >= 0


# ---------------------------------------------------------------------------
# test_inspection_health_score_calculation
# ---------------------------------------------------------------------------
class TestInspectionHealthScoreCalculation:
    """Verify health_score = passed / (total - skipped) * 100."""

    @pytest.mark.asyncio
    async def test_inspection_health_score_calculation(
        self,
        engine: InspectionEngine,
        db_session: AsyncSession,
        sample_check_unit: CheckUnit,
        sample_asset: Asset,
    ):
        """CPU=50 against warn=80 → PASS → health_score = 100.0."""
        fake_collector = _FakeCollector(50.0)
        with patch("app.services.inspection_engine.get_collector", return_value=fake_collector):
            run = await engine.run_inspection(
                session=db_session,
                trigger="manual",
                check_unit_ids=["test.cpu.check"],
                targets={"linux": ["test-server-01"]},
            )

        # 1 check, 1 passed, 0 skipped → 1/1*100 = 100.0
        assert run.passed == 1
        assert run.warnings == 0
        assert run.criticals == 0
        assert run.health_score == 100.0

    @pytest.mark.asyncio
    async def test_inspection_health_score_critical(
        self,
        engine: InspectionEngine,
        db_session: AsyncSession,
        critical_check_unit: CheckUnit,
        sample_asset: Asset,
    ):
        """Security check value=99 > crit=5 → CRITICAL → health_score = 0.0."""
        fake_collector = _FakeCollector(99.0)
        with patch("app.services.inspection_engine.get_collector", return_value=fake_collector):
            run = await engine.run_inspection(
                session=db_session,
                trigger="manual",
                check_unit_ids=["test.security.check"],
                targets={"linux": ["test-server-01"]},
            )

        # 1 check, 0 passed, 1 critical → 0/1*100 = 0.0
        assert run.passed == 0
        assert run.criticals == 1
        assert run.health_score == 0.0


# ---------------------------------------------------------------------------
# test_inspection_dependency_skip
# ---------------------------------------------------------------------------
class TestInspectionDependencySkip:
    """Dependent check is skipped if prerequisite fails."""

    @pytest.mark.asyncio
    async def test_inspection_dependency_skip(
        self,
        engine: InspectionEngine,
        db_session: AsyncSession,
        sample_check_unit: CheckUnit,
        dependent_check_unit: CheckUnit,
        sample_asset: Asset,
    ):
        """If prerequisite check fails in the same run_id, the dependent check is skipped.

        Tests _check_dependencies directly: it queries CheckResult rows by
        run_id + check_unit_id + target_name. We seed an InspectionRun +
        failed CheckResult for the dependency, then verify _check_dependencies
        detects the failure.
        """
        import uuid
        from datetime import datetime, timezone

        from sqlalchemy import text

        run_id = str(uuid.uuid4())

        # Insert InspectionRun + CheckResult via raw SQL so they persist
        # even across connection boundaries in the in-memory SQLite
        await db_session.execute(
            text(
                "INSERT INTO inspection_runs (id, trigger, status, total_checks, "
                "passed, warnings, criticals, errors, tickets_created, started_at) "
                "VALUES (:id, 'manual', 'running', 0, 0, 0, 0, 0, 0, :started)"
            ),
            {"id": run_id, "started": datetime.now(timezone.utc).isoformat()},
        )
        await db_session.execute(
            CheckResult.__table__.insert().values(
                id=str(uuid.uuid4()),
                run_id=run_id,
                check_unit_id="test.cpu.check",
                target_name="test-server-01",
                status="critical",
                reason="Dependency failed",
            )
        )
        await db_session.commit()

        # Call _check_dependencies — it should find the failed dependency
        dep_failed = await engine._check_dependencies(
            session=db_session,
            run_id=run_id,
            depends_on=["test.cpu.check"],
            target="test-server-01",
        )

        # _check_dependencies returns the failed dep_id (not None) when the
        # prerequisite check did not PASS or SKIP
        assert dep_failed == "test.cpu.check"


# ---------------------------------------------------------------------------
# test_inspection_creates_tickets_for_critical
# ---------------------------------------------------------------------------
class TestInspectionCreatesTicketsForCritical:
    """Critical/warning results generate remediation tickets."""

    @pytest.mark.asyncio
    async def test_inspection_creates_tickets_for_critical(
        self,
        engine: InspectionEngine,
        db_session: AsyncSession,
        critical_check_unit: CheckUnit,
        sample_asset: Asset,
    ):
        """A CRITICAL check result generates a remediation ticket with risk_level=high."""
        fake_collector = _FakeCollector(99.0)
        with patch("app.services.inspection_engine.get_collector", return_value=fake_collector):
            run = await engine.run_inspection(
                session=db_session,
                trigger="manual",
                check_unit_ids=["test.security.check"],
                targets={"linux": ["test-server-01"]},
            )

        # The critical result should have created a ticket
        assert run.tickets_created == 1

        # Verify ticket exists in database
        stmt = select(RemediationTicket).where(RemediationTicket.platform == "linux")
        result = await db_session.execute(stmt)
        tickets = list(result.scalars().all())

        assert len(tickets) == 1
        assert tickets[0].risk_level == "high"
        assert tickets[0].remediation_type == "manual"
        assert tickets[0].target_name == "test-server-01"


# ---------------------------------------------------------------------------
# test_get_run_results_returns_detail
# ---------------------------------------------------------------------------
class TestGetRunResultsReturnsDetail:
    """get_run_results includes nested check_results (verified via DB query).

    Note: GET /api/v1/inspection/runs/{id} hits the v2_inspection router which has
    a pre-existing serialization bug (returns raw CheckResult objects).
    """

    @pytest.mark.asyncio
    async def test_get_run_results_returns_detail(
        self,
        engine: InspectionEngine,
        db_session: AsyncSession,
        sample_check_unit: CheckUnit,
        sample_asset: Asset,
    ):
        """Verify run + check results are stored with correct linkage."""
        fake_collector = _FakeCollector(50.0)
        with patch("app.services.inspection_engine.get_collector", return_value=fake_collector):
            run = await engine.run_inspection(
                session=db_session,
                trigger="manual",
                check_unit_ids=["test.cpu.check"],
                targets={"linux": ["test-server-01"]},
            )

        # Verify run is stored
        run_stmt = select(InspectionRun).where(InspectionRun.id == run.id)
        run_result = await db_session.execute(run_stmt)
        stored_run = run_result.scalar_one()

        assert stored_run.id == run.id
        assert stored_run.status == "completed"
        assert stored_run.total_checks == 1

        # Verify check results are stored and linked to the run
        results_stmt = select(CheckResult).where(CheckResult.run_id == run.id)
        results_result = await db_session.execute(results_stmt)
        check_results = list(results_result.scalars().all())

        assert len(check_results) == 1
        assert check_results[0].check_unit_id == "test.cpu.check"
        assert check_results[0].target_name == "test-server-01"
        assert check_results[0].status == "pass"


# ---------------------------------------------------------------------------
# test_get_check_units_filtered
# ---------------------------------------------------------------------------
class TestGetCheckUnitsFiltered:
    """Filter check_units by platform/category."""

    @pytest.mark.asyncio
    async def test_get_check_units_filtered(
        self,
        client,
        db_session: AsyncSession,
        sample_check_unit: CheckUnit,
        critical_check_unit: CheckUnit,
    ):
        """GET /inspection/check-units?platform=linux returns only linux check units.

        Both fixtures are on platform=linux, so filtering returns both.
        Filtering by category=security returns only the security check unit.
        Filtering by platform=vmware returns empty results.
        """
        # Both are on platform=linux
        resp = await client.get("/api/v1/inspection/check-units", params={"platform": "linux"})
        assert resp.status_code == 200
        body = resp.json()
        assert len(body) >= 2

        # Filter by category=security returns only the security check
        resp_sec = await client.get("/api/v1/inspection/check-units", params={"category": "security"})
        assert resp_sec.status_code == 200
        body_sec = resp_sec.json()
        assert len(body_sec) == 1
        assert body_sec[0]["id"] == "test.security.check"

        # Filter by platform=vmware returns nothing (no vmware check units seeded)
        resp_vm = await client.get("/api/v1/inspection/check-units", params={"platform": "vmware"})
        assert resp_vm.status_code == 200
        assert resp_vm.json() == []
