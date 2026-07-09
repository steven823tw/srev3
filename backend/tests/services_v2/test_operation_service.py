# -*- coding: utf-8 -*-
"""Tests for app.services.v2.operation_service.OperationService

Covers:
- list_operations() returns all 90 registered operations
- list_operations() filters by category / risk_level
- get_operation() returns operation detail or None for unknown
- execute() returns success for valid operations (simulation path)
- execute() returns failure for invalid operation IDs
- execute() returns failure for missing required params
- execute_batch() executes multiple operations
- execute_batch() stops on failure when stop_on_failure=True
- execute_batch() continues on failure when stop_on_failure=False
- get_history() records execution results
"""
from __future__ import annotations

import pytest
import pytest_asyncio

from app.services.v2.operation_service import OperationService


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest_asyncio.fixture
async def op_service(db_session):
    """Return an OperationService bound to the test session."""
    return OperationService(db_session)


def test_list_operations_returns_all(op_service):
    """list_operations() with no filters should return all registered ops."""
    result = op_service.list_operations()
    assert isinstance(result, list)
    assert len(result) > 0
    # Each entry must have the expected keys
    entry = result[0]
    assert "id" in entry
    assert "name" in entry
    assert "category" in entry
    assert "risk_level" in entry
    assert "params_schema" in entry


def test_list_operations_filter_by_category(op_service):
    """list_operations(category='infra') should only return infra ops."""
    result = op_service.list_operations(category="infra")
    assert len(result) > 0
    for entry in result:
        assert entry["category"] == "infra"


def test_list_operations_filter_by_risk(op_service):
    """list_operations(risk_level='low') should only return low-risk ops."""
    result = op_service.list_operations(risk_level="low")
    assert len(result) > 0
    for entry in result:
        assert entry["risk_level"] == "low"


def test_list_operations_filter_combined(op_service):
    """Combined category + risk filter should intersect."""
    result = op_service.list_operations(category="infra", risk_level="low")
    for entry in result:
        assert entry["category"] == "infra"
        assert entry["risk_level"] == "low"


def test_get_operation_returns_detail(op_service):
    """get_operation() for a known ID should return its schema."""
    result = op_service.get_operation("infra.ping")
    assert result is not None
    assert result["id"] == "infra.ping"
    assert result["name"] == "Ping Host"
    assert "target" in result["params_schema"]


def test_get_operation_returns_none_for_unknown(op_service):
    """get_operation() for an unknown ID returns None."""
    assert op_service.get_operation("nonexistent.op") is None


# ---------------------------------------------------------------------------
# Execute tests
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_execute_success(op_service):
    """execute() should succeed for a valid simulation-path operation."""
    result = await op_service.execute("infra.ping", {"target": "web-01"})
    assert result.success is True
    assert result.operation_id == "infra.ping"
    assert result.error is None
    assert result.duration_ms >= 0
    assert "target" in result.output


@pytest.mark.asyncio
async def test_execute_output_contains_params(op_service):
    """execute() output should reflect the input params."""
    result = await op_service.execute("infra.ping", {"target": "db-01"})
    assert result.success is True
    assert result.output.get("target") == "db-01"


@pytest.mark.asyncio
async def test_execute_returns_failure_for_unknown_op(op_service):
    """execute() for an unknown operation should return failure."""
    result = await op_service.execute("nonexistent.op", {"target": "x"})
    assert result.success is False
    assert result.error is not None


@pytest.mark.asyncio
async def test_execute_returns_failure_for_missing_params(op_service):
    """execute() with missing required params should return failure."""
    result = await op_service.execute("infra.ping", {})
    assert result.success is False
    assert result.error is not None


@pytest.mark.asyncio
async def test_execute_records_history(op_service):
    """execute() should record to history."""
    initial = len(op_service.get_history())
    await op_service.execute("infra.ping", {"target": "test"})
    history = op_service.get_history()
    assert len(history) == initial + 1
    assert history[-1]["operation_id"] == "infra.ping"


# ---------------------------------------------------------------------------
# Batch tests
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_execute_batch_all_success(op_service):
    """execute_batch() with all valid ops should succeed."""
    ops = [
        {"operation_id": "infra.ping", "params": {"target": "web-01"}},
        {"operation_id": "infra.dns_check", "params": {"hostname": "example.com"}},
    ]
    result = await op_service.execute_batch(ops)
    assert result.executed == 2
    assert result.succeeded == 2
    assert result.failed == 0
    assert result.all_successful is True


@pytest.mark.asyncio
async def test_execute_batch_stops_on_failure(op_service):
    """execute_batch(stop_on_failure=True) should stop at first failure."""
    ops = [
        {"operation_id": "infra.ping", "params": {"target": "web-01"}},
        {"operation_id": "infra.ping", "params": {}},  # missing target → fails
        {"operation_id": "infra.ping", "params": {"target": "web-03"}},
    ]
    result = await op_service.execute_batch(ops, stop_on_failure=True)
    assert result.executed == 2  # stopped after 2nd (failed)
    assert result.succeeded == 1
    assert result.failed == 1


@pytest.mark.asyncio
async def test_execute_batch_continues_on_failure(op_service):
    """execute_batch(stop_on_failure=False) should continue past failures."""
    ops = [
        {"operation_id": "infra.ping", "params": {"target": "web-01"}},
        {"operation_id": "infra.ping", "params": {}},  # fails
        {"operation_id": "infra.ping", "params": {"target": "web-03"}},
    ]
    result = await op_service.execute_batch(ops, stop_on_failure=False)
    assert result.executed == 3  # all executed
    assert result.succeeded == 2
    assert result.failed == 1


@pytest.mark.asyncio
async def test_execute_batch_empty_list(op_service):
    """execute_batch() with empty list should return zero counts."""
    result = await op_service.execute_batch([])
    assert result.total == 0
    assert result.executed == 0


# ---------------------------------------------------------------------------
# History tests
# ---------------------------------------------------------------------------


def test_get_history_limit(op_service):
    """get_history(limit=N) should return at most N entries."""
    from app.services.v2.operation_service import _shared_history
    _shared_history.clear()
    # Manually populate history
    for i in range(5):
        _shared_history.append({"operation_id": f"op-{i}"})
    assert len(op_service.get_history(limit=3)) == 3
    assert len(op_service.get_history(limit=10)) == 5
