# -*- coding: utf-8 -*-
"""E2E tests for V2 Operations API.

Tests the full HTTP lifecycle:
- List operations catalog
- Get operation detail
- Execute single operation
- Execute batch operations
- Get execution history
"""
from __future__ import annotations

import pytest


# ---------------------------------------------------------------------------
# Catalog tests
# ---------------------------------------------------------------------------


class TestOperationsCatalog:
    """Test GET /api/v1/operations endpoints."""

    @pytest.mark.asyncio
    async def test_list_operations_returns_all(self, client):
        """GET /operations should return the full catalog."""
        response = await client.get("/api/v1/operations")
        assert response.status_code == 200
        data = response.json()
        assert "items" in data
        assert "total" in data
        assert data["total"] > 0

    @pytest.mark.asyncio
    async def test_list_operations_filter_by_category(self, client):
        """GET /operations?category=infra should filter."""
        response = await client.get("/api/v1/operations?category=infra")
        assert response.status_code == 200
        data = response.json()
        for item in data["items"]:
            assert item["category"] == "infra"

    @pytest.mark.asyncio
    async def test_list_operations_filter_by_risk(self, client):
        """GET /operations?risk_level=low should filter."""
        response = await client.get("/api/v1/operations?risk_level=low")
        assert response.status_code == 200
        data = response.json()
        for item in data["items"]:
            assert item["risk_level"] == "low"

    @pytest.mark.asyncio
    async def test_get_operation_detail(self, client):
        """GET /operations/{id} should return operation schema."""
        response = await client.get("/api/v1/operations/infra.ping")
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == "infra.ping"
        assert "target" in data["params_schema"]

    @pytest.mark.asyncio
    async def test_get_operation_not_found(self, client):
        """GET /operations/{unknown} should return 404."""
        response = await client.get("/api/v1/operations/nonexistent.op")
        assert response.status_code == 404


# ---------------------------------------------------------------------------
# Execute tests
# ---------------------------------------------------------------------------


class TestOperationsExecute:
    """Test POST /api/v1/operations/execute endpoints."""

    @pytest.mark.asyncio
    async def test_execute_single_operation(self, client):
        """POST /operations/execute should run operation and return result."""
        response = await client.post(
            "/api/v1/operations/execute",
            json={"operation_id": "infra.ping", "params": {"target": "web-01"}},
        )
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["operation_id"] == "infra.ping"
        assert "output" in data

    @pytest.mark.asyncio
    async def test_execute_invalid_params_returns_400(self, client):
        """POST /operations/execute with bad params should return 400."""
        response = await client.post(
            "/api/v1/operations/execute",
            json={"operation_id": "infra.ping", "params": {}},
        )
        assert response.status_code == 400

    @pytest.mark.asyncio
    async def test_execute_unknown_operation_returns_400(self, client):
        """POST /operations/execute with unknown op should return 400."""
        response = await client.post(
            "/api/v1/operations/execute",
            json={"operation_id": "nonexistent.op", "params": {"target": "x"}},
        )
        assert response.status_code == 400

    @pytest.mark.asyncio
    async def test_execute_output_contains_target(self, client):
        """Execution output should contain the target param."""
        response = await client.post(
            "/api/v1/operations/execute",
            json={"operation_id": "infra.ping", "params": {"target": "db-01"}},
        )
        assert response.status_code == 200
        data = response.json()
        assert data["output"]["target"] == "db-01"


# ---------------------------------------------------------------------------
# Batch tests
# ---------------------------------------------------------------------------


class TestOperationsBatch:
    """Test POST /api/v1/operations/batch endpoints."""

    @pytest.mark.asyncio
    async def test_batch_execute_all_success(self, client):
        """POST /operations/batch should execute multiple ops."""
        response = await client.post(
            "/api/v1/operations/batch",
            json={
                "operations": [
                    {"operation_id": "infra.ping", "params": {"target": "web-01"}},
                    {"operation_id": "infra.dns_check", "params": {"hostname": "example.com"}},
                ],
                "stop_on_failure": True,
            },
        )
        assert response.status_code == 200
        data = response.json()
        assert data["executed"] == 2
        assert data["succeeded"] == 2
        assert data["all_successful"] is True

    @pytest.mark.asyncio
    async def test_batch_stop_on_failure(self, client):
        """Batch with stop_on_failure should stop at first failure."""
        response = await client.post(
            "/api/v1/operations/batch",
            json={
                "operations": [
                    {"operation_id": "infra.ping", "params": {"target": "web-01"}},
                    {"operation_id": "infra.ping", "params": {}},  # fails
                    {"operation_id": "infra.ping", "params": {"target": "web-03"}},
                ],
                "stop_on_failure": True,
            },
        )
        assert response.status_code == 200
        data = response.json()
        assert data["executed"] == 2
        assert data["failed"] == 1

    @pytest.mark.asyncio
    async def test_batch_continue_on_failure(self, client):
        """Batch without stop_on_failure should execute all."""
        response = await client.post(
            "/api/v1/operations/batch",
            json={
                "operations": [
                    {"operation_id": "infra.ping", "params": {"target": "web-01"}},
                    {"operation_id": "infra.ping", "params": {}},  # fails
                    {"operation_id": "infra.ping", "params": {"target": "web-03"}},
                ],
                "stop_on_failure": False,
            },
        )
        assert response.status_code == 200
        data = response.json()
        assert data["executed"] == 3
        assert data["succeeded"] == 2


# ---------------------------------------------------------------------------
# History tests
# ---------------------------------------------------------------------------


class TestOperationsHistory:
    """Test GET /api/v1/operations/history/recent endpoints."""

    @pytest.mark.asyncio
    async def test_history_empty(self, client):
        """History endpoint should return valid structure even with no history."""
        response = await client.get("/api/v1/operations/history/recent")
        assert response.status_code == 200
        data = response.json()
        assert "items" in data
        assert "total" in data

    @pytest.mark.asyncio
    async def test_history_records_executions(self, client):
        """After executing an operation, history should reflect it."""
        # Execute an op first
        await client.post(
            "/api/v1/operations/execute",
            json={"operation_id": "infra.ping", "params": {"target": "hist-test"}},
        )
        # Check history
        response = await client.get("/api/v1/operations/history/recent?limit=10")
        assert response.status_code == 200
        data = response.json()
        # At least one entry should exist (from this or prior tests)
        assert data["total"] >= 1
