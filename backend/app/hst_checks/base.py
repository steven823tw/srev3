"""HST Check Base — abstract base class for all health checks."""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any


class Severity(str, Enum):
    """Check severity level."""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class CheckStatus(str, Enum):
    """Check result status."""
    PASS = "pass"
    WARNING = "warning"
    CRITICAL = "critical"
    ERROR = "error"
    SKIPPED = "skipped"


@dataclass
class CheckResult:
    """Result of a single health check."""
    check_id: str
    check_name: str
    target: str  # hostname, VM name, datastore name, etc.
    status: CheckStatus
    actual_value: Any = None
    expected_value: Any = None
    reason: str = ""
    fix_suggestion: str = ""
    severity: Severity = Severity.MEDIUM
    duration_ms: int = 0
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


class BaseHstCheck(ABC):
    """Abstract base class for HST health checks.

    Each check has:
    - id: Unique identifier (e.g., "ESXI-8X-100001")
    - name: Human-readable name
    - description: What this check verifies
    - severity: How critical a failure is
    - category: esxi, vm, datastore, cluster
    """

    check_id: str = ""
    check_name: str = ""
    description: str = ""
    severity: Severity = Severity.MEDIUM
    category: str = ""

    @abstractmethod
    async def execute(self, si: Any, target: str) -> CheckResult:
        """Execute the check against a target.

        Args:
            si: pyVmomi ServiceInstance
            target: Target name (hostname, VM name, etc.)

        Returns:
            CheckResult with status and details.
        """
        ...

    async def safe_execute(self, si: Any, target: str) -> CheckResult:
        """Execute with error handling."""
        import time
        start = time.monotonic()
        try:
            result = await self.execute(si, target)
            result.duration_ms = int((time.monotonic() - start) * 1000)
            return result
        except Exception as e:
            return CheckResult(
                check_id=self.check_id,
                check_name=self.check_name,
                target=target,
                status=CheckStatus.ERROR,
                reason=str(e),
                severity=self.severity,
                duration_ms=int((time.monotonic() - start) * 1000),
            )
