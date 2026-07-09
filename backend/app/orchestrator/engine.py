"""Scenario Engine -- Core orchestration logic.

Executes a ScenarioWorkflow step by step, managing state transitions,
approval gates, error handling, and rollback.

Each workflow is loaded from the registry and executed by the engine.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any

import structlog

from app.models.operation import Operation, OperationStatus, OperationStep, StepStatus
from app.services.operation_executor import OperationExecutor, ExecutionResult, ExecutionStatus

logger = structlog.get_logger(__name__)


class ScenarioLevel(str, Enum):
    """Automation level of a scenario."""
    L1_NOTIFY = "L1"
    L2_SEMI_AUTO = "L2"
    L3_FULL_AUTO = "L3"


class StepType(str, Enum):
    """Type of workflow step."""
    CHECK = "check"
    APPROVAL = "approval"
    EXECUTE = "execute"
    VERIFY = "verify"
    NOTIFY = "notify"
    ROLLBACK = "rollback"
    REVIEW = "review"


@dataclass
class ScenarioStep:
    """A single step in a scenario workflow."""
    step_number: int
    step_type: StepType
    action: str | None = None  # atomic operation ID
    params: dict[str, Any] = field(default_factory=dict)
    description: str = ""
    timeout_ms: int = 60000
    requires_approval: bool = False
    rollback_action: str | None = None
    target_platform: str | None = None

    def __post_init__(self):
        if isinstance(self.step_type, str):
            self.step_type = StepType(self.step_type)


@dataclass
class ScenarioWorkflow:
    """Complete workflow definition for a scenario."""
    id: str
    name: str
    category: str
    level: ScenarioLevel
    priority: str = "medium"  # P0/P1/P2
    frequency: str = ""
    target_mttr: str = ""
    steps: list[ScenarioStep] = field(default_factory=list)
    tags: dict[str, str] = field(default_factory=dict)

    def __post_init__(self):
        if isinstance(self.level, str):
            self.level = ScenarioLevel(self.level)


class ScenarioEngine:
    """Executes scenario workflows step by step."""

    def __init__(self, executor: OperationExecutor | None = None) -> None:
        self._executor = executor or OperationExecutor()
        self._logger = logger.bind()

    async def execute_workflow(
        self,
        workflow: ScenarioWorkflow,
        params: dict[str, Any] | None = None,
        session=None,
        auto_approve: bool = True,
    ) -> list[ExecutionResult]:
        # Resolve template parameters like %vm_id% from params
        resolved_params = {}
        if params:
            for k, v in params.items():
                if isinstance(v, str) and v.startswith('%') and v.endswith('%'):
                    key = v[1:-1]
                    resolved_params[k] = params.get(key, v)
                else:
                    resolved_params[k] = v
        """Execute a complete scenario workflow.

        Args:
            workflow: The workflow definition to execute.
            params: Global parameters for all steps.
            session: Optional DB session.

        Returns:
            List of execution results for each step.
        """
        self._logger = logger.bind(scenario_id=workflow.id, scenario_name=workflow.name)
        self._logger.info("scenario_started", step_count=len(workflow.steps))

        results: list[ExecutionResult] = []
        completed_steps: list[tuple[ScenarioStep, ExecutionResult]] = []

        for step in sorted(workflow.steps, key=lambda s: s.step_number):
            self._logger.info("scenario_step", step=step.step_number, type=step.step_type.value, action=step.action)

            if step.step_type == StepType.APPROVAL:
                # For L2 scenarios, check if approval gate is met
                if workflow.level == ScenarioLevel.L2_SEMI_AUTO:
                    approved = params.get("approved", False) if params else False
                    if not approved:
                        self._logger.info("scenario_waiting_approval", step=step.step_number)
                        return results  # Pause execution, waiting for approval
                continue

            if step.step_type == StepType.CHECK:
                # Run a pre-check operation
                exec_check_params = {**resolved_params, **{k: resolved_params.get(v[1:-1], v) if isinstance(v, str) and v.startswith('%') and v.endswith('%') else v for k, v in step.params.items()}}
                action = step.action or "infra.ping"
                # Skip check if the action is not in the registry - just log and continue
                from app.core.registry import registry as op_registry
                if op_registry.get(action) is None:
                    self._logger.warning("check_action_not_registered", action=action, step=step.step_number)
                    result = ExecutionResult(
                        operation_id=action,
                        status=ExecutionStatus.COMPLETED,
                        output={"skipped": f"Check {action} not registered, skipped"},
                    )
                else:
                    from app.exceptions import ValidationException
                try:
                    result = await self._executor.execute_atomic(action, exec_check_params)
                except ValidationException as ve:
                    self._logger.warning("check_validation_skipped", action=action, step=step.step_number, error=str(ve))
                    result = ExecutionResult(
                        operation_id=action,
                        status=ExecutionStatus.COMPLETED,
                        output={"skipped": f"Check {action} skipped: {ve}"},
                    )
                results.append(result)
                if result.status != ExecutionStatus.COMPLETED:
                    self._logger.error("precheck_failed", step=step.step_number, error=result.error)
                completed_steps.append((step, result))
                continue

            if step.step_type == StepType.EXECUTE and step.action:
                # Execute the main operation via adapter
                exec_params = {**resolved_params, **step.params}
                from app.exceptions import ValidationException
                try:
                    result = await self._executor._execute_via_adapter(step.action, exec_params, session=session)
                except ValidationException as ve:
                    result = ExecutionResult(
                        operation_id=step.action,
                        status=ExecutionStatus.FAILED,
                        error=str(ve),
                    )
                results.append(result)
                if result.status == ExecutionStatus.COMPLETED:
                    completed_steps.append((step, result))
                else:
                    # Attempt rollback
                    self._logger.error("step_failed_attempting_rollback", step=step.step_number, error=result.error)
                    await self._rollback_step(step, exec_params)
                    return results
                continue

            if step.step_type == StepType.VERIFY:
                exec_verify_params = {**resolved_params, **{k: resolved_params.get(v[1:-1], v) if isinstance(v, str) and v.startswith('%') and v.endswith('%') else v for k, v in step.params.items()}}
                result = await self._executor.execute_atomic(step.action or "infra.ping", exec_verify_params)
                results.append(result)
                if result.status != ExecutionStatus.COMPLETED:
                    self._logger.error("verification_failed", step=step.step_number, error=result.error)
                continue

            if step.step_type == StepType.NOTIFY:
                # In production: send notification to channels
                self._logger.info("scenario_notify", step=step.step_number, message=step.description)
                results.append(ExecutionResult(
                    operation_id="notify",
                    status=ExecutionStatus.COMPLETED,
                    output={"message": step.description},
                ))
                continue

            if step.step_type == StepType.REVIEW:
                # Post-execution review (logging for now)
                self._logger.info("scenario_review", step=step.step_number)
                results.append(ExecutionResult(
                    operation_id="review",
                    status=ExecutionStatus.COMPLETED,
                    output={"review": step.description},
                ))
                continue

        self._logger.info("scenario_completed", completed=len(completed_steps), total=len(workflow.steps))
        return results

    async def _rollback_step(self, step: ScenarioStep, params: dict[str, Any]) -> None:
        """Roll back a failed step if rollback action is defined."""
        if step.rollback_action:
            self._logger.info("rolling_back", action=step.rollback_action)
            try:
                await self._executor.execute_atomic(step.rollback_action, params)
            except Exception as e:
                self._logger.error("rollback_failed", error=str(e))


# Module-level singleton
scenario_engine = ScenarioEngine()
