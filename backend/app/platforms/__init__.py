"""Platform Adapter — Abstract Base

Defines the interface that all platform adapters (vSphere, KVM, FusionCompute,
CNware, OpenStack, SSH) must implement. Each adapter wraps a specific
infrastructure platform's API/SDK and provides a uniform execution interface
for the operation executor.

The adapter is selected at runtime by AdapterFactory based on the
platform type stored in the asset record.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any

import structlog

logger = structlog.get_logger(__name__)


class PlatformType(str, Enum):
    """Supported infrastructure platform types."""
    VSPHERE = "vsphere"
    KVM = "kvm"
    FUSIONCOMPUTE = "fusioncompute"
    CNWARE = "cnware"
    OPENSTACK = "openstack"
    SSH_LINUX = "ssh_linux"
    KUBERNETES = "kubernetes"
    PHYSICAL = "physical"
    STORAGE_ARRAY = "storage_array"
    NETWORK = "network"


@dataclass
class AdapterResult:
    """Standardized result from any platform adapter execution."""
    success: bool
    data: dict[str, Any] = field(default_factory=dict)
    error: str | None = None
    duration_ms: int = 0
    started_at: datetime | None = None
    completed_at: datetime | None = None


class PlatformAdapter(ABC):
    """Abstract base for all platform adapters.

    Each adapter wraps authentication, connection, and operation execution
    for a specific infrastructure platform type. Adapters are stateless
    beyond configuration; connections are established per-operation.
    """

    def __init__(self, config: dict[str, Any] | None = None) -> None:
        self._config = config or {}
        self._logger = logger.bind(platform=self.platform_type.value)

    @property
    @abstractmethod
    def platform_type(self) -> PlatformType:
        """Return the platform type this adapter handles."""
        ...

    @abstractmethod
    async def test_connection(self) -> AdapterResult:
        """Test connectivity to the platform.

        Returns:
            AdapterResult with success status, optional version info.
        """
        ...

    @abstractmethod
    async def sync_devices(self) -> AdapterResult:
        """Synchronize device inventory from the platform.

        Returns:
            AdapterResult with device list in data['devices'].
        """
        ...

    @abstractmethod
    async def execute(
        self,
        operation_id: str,
        params: dict[str, Any],
    ) -> AdapterResult:
        """Execute a single atomic operation against the platform.

        Args:
            operation_id: The atomic operation ID (e.g. 'compute.vm_migrate').
            params: Parameters for the operation.

        Returns:
            AdapterResult with operation output or error.
        """
        ...

    async def _measure(
        self,
        coro,
    ) -> AdapterResult:
        """Wrap an async call with timing and error handling."""
        started = datetime.now(timezone.utc)
        try:
            result = await coro
            elapsed = int((datetime.now(timezone.utc) - started).total_seconds() * 1000)
            if isinstance(result, AdapterResult):
                result.duration_ms = elapsed
                result.started_at = started
                result.completed_at = datetime.now(timezone.utc)
                return result
            return AdapterResult(
                success=True,
                data=result if isinstance(result, dict) else {"output": str(result)},
                duration_ms=elapsed,
                started_at=started,
                completed_at=datetime.now(timezone.utc),
            )
        except Exception as e:
            elapsed = int((datetime.now(timezone.utc) - started).total_seconds() * 1000)
            self._logger.error("adapter_execution_failed", error=str(e), duration_ms=elapsed)
            return AdapterResult(
                success=False,
                error=str(e),
                duration_ms=elapsed,
                started_at=started,
                completed_at=datetime.now(timezone.utc),
            )
