# -*- coding: utf-8 -*-
"""SREv4 Operations Service — 原子操作执行引擎

- 统一使用构造器注入 ``session``
- 审计日志 + 执行历史追踪
- 支持批量操作（可选失败停止）
- 返回 ``SimpleNamespace``（dot-access）便于 API 层序列化

使用方式::

    svc = OperationService(session)
    result = await svc.execute("infra.ping", {"target": "web-01"})
    results = await svc.execute_batch([...])
"""
from __future__ import annotations

import time
from collections import deque
from types import SimpleNamespace
from typing import Any

import structlog
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.registry import registry
from app.services.operation_executor import (
    ExecutionResult,
    ExecutionStatus,
    OperationExecutor,
)

logger = structlog.get_logger(__name__)

# Module-level shared history store with bounded capacity (max 200 entries)
# Survives across request-scoped service instances
_shared_history: deque[dict[str, Any]] = deque(maxlen=200)


class OperationService:
    """SREv4 运维操作服务。

    - 执行历史记录（有界缓冲区，最多 200 条）
    - 审计日志
    - 批量执行 + 回滚
    """

    def __init__(self, session: AsyncSession) -> None:
        self._session = session
        self._executor = OperationExecutor()

    # ------------------------------------------------------------------
    # 操作目录查询
    # ------------------------------------------------------------------

    def list_operations(
        self,
        category: str | None = None,
        risk_level: str | None = None,
    ) -> list[dict[str, Any]]:
        """获取可用操作列表（支持按分类/风险筛选）。"""
        all_ops = registry.list_all()
        result = []
        for op in all_ops:
            if category and op.category.value != category:
                continue
            if risk_level and op.risk_level.value != risk_level:
                continue
            result.append({
                "id": op.id,
                "name": op.name,
                "category": op.category.value,
                "risk_level": op.risk_level.value,
                "description": op.description,
                "params_schema": op.params_schema,
                "requires_approval": op.requires_approval,
                "reversible": op.reversible,
            })
        return result

    def get_operation(self, operation_id: str) -> dict[str, Any] | None:
        """获取单个操作的定义。"""
        op = registry.get(operation_id)
        if op is None:
            return None
        return {
            "id": op.id,
            "name": op.name,
            "category": op.category.value,
            "risk_level": op.risk_level.value,
            "description": op.description,
            "params_schema": op.params_schema,
            "requires_approval": op.requires_approval,
            "reversible": op.reversible,
        }

    # ------------------------------------------------------------------
    # 单操作执行
    # ------------------------------------------------------------------

    async def execute(
        self,
        operation_id: str,
        params: dict[str, Any],
        user_id: int | None = None,
    ) -> SimpleNamespace:
        """执行单个原子操作。

        Returns:
            SimpleNamespace: 包含 success/output/duration_ms/status 的执行结果。
        """
        started = time.monotonic()
        try:
            exec_result: ExecutionResult = await self._executor.execute_atomic(
                operation_id, params
            )
            duration_ms = int((time.monotonic() - started) * 1000)

            success = exec_result.status == ExecutionStatus.COMPLETED

            # 审计日志
            logger.info(
                "operation_executed_v4",
                operation_id=operation_id,
                user_id=user_id,
                success=success,
                duration_ms=duration_ms,
            )

            # 记录历史
            history_entry = {
                "operation_id": operation_id,
                "params": params,
                "success": success,
                "duration_ms": duration_ms,
                "error": exec_result.error,
            }
            _shared_history.append(history_entry)

            return SimpleNamespace(
                success=success,
                operation_id=operation_id,
                output=exec_result.output,
                error=exec_result.error,
                duration_ms=duration_ms,
                status=exec_result.status.value,
            )
        except Exception as exc:
            duration_ms = int((time.monotonic() - started) * 1000)
            logger.error(
                "operation_failed_v4",
                operation_id=operation_id,
                user_id=user_id,
                error=str(exc),
                duration_ms=duration_ms,
            )
            _shared_history.append({
                "operation_id": operation_id,
                "params": params,
                "success": False,
                "duration_ms": duration_ms,
                "error": str(exc),
            })
            return SimpleNamespace(
                success=False,
                operation_id=operation_id,
                output={},
                error=str(exc),
                duration_ms=duration_ms,
                status=ExecutionStatus.FAILED.value,
            )

    # ------------------------------------------------------------------
    # 批量执行
    # ------------------------------------------------------------------

    async def execute_batch(
        self,
        operations: list[dict[str, Any]],
        user_id: int | None = None,
        stop_on_failure: bool = True,
    ) -> SimpleNamespace:
        """批量执行多个原子操作。

        Args:
            operations: 每个元素为 {"operation_id": ..., "params": ...}
            user_id: 当前用户 ID
            stop_on_failure: 遇到失败时是否停止后续操作

        Returns:
            SimpleNamespace: 包含 results 列表和 summary 统计。
        """
        results: list[SimpleNamespace] = []
        started = time.monotonic()

        for op_def in operations:
            op_id = op_def.get("operation_id", "")
            params = op_def.get("params", {})

            result = await self.execute(op_id, params, user_id=user_id)
            results.append(result)

            if stop_on_failure and not result.success:
                logger.warning(
                    "batch_stopped_on_failure",
                    operation_id=op_id,
                    completed=len(results),
                    total=len(operations),
                )
                break

        total_ms = int((time.monotonic() - started) * 1000)
        succeeded = sum(1 for r in results if r.success)

        logger.info(
            "batch_complete_v4",
            total=len(operations),
            executed=len(results),
            succeeded=succeeded,
            failed=len(results) - succeeded,
            duration_ms=total_ms,
            user_id=user_id,
        )

        return SimpleNamespace(
            results=results,
            total=len(operations),
            executed=len(results),
            succeeded=succeeded,
            failed=len(results) - succeeded,
            duration_ms=total_ms,
            all_successful=succeeded == len(results) and len(results) == len(operations),
        )

    # ------------------------------------------------------------------
    # 执行历史
    # ------------------------------------------------------------------

    def get_history(self, limit: int = 50) -> list[dict[str, Any]]:
        """获取最近的执行历史（最多 limit 条）。"""
        return list(_shared_history)[-limit:]
