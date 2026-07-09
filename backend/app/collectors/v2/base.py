"""BaseCollector — abstract interface for SREv4 data collection.

Provides adapter-aware result variants.
Supports two strategies:
- **AdapterCollector**: delegates to a V4 PlatformAdapter
- **Direct collectors** (SSH, API): implement their own collection logic
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any

import structlog

logger = structlog.get_logger(__name__)


@dataclass
class CollectResult:
    """Result of a data collection attempt.

    Attributes:
        success: Whether the collection succeeded.
        raw_value: The raw output from the collector.
        error: Error message if collection failed.
        duration_ms: Collection time in milliseconds.
        metadata: Optional metadata (platform type, adapter info, etc.).
    """
    success: bool
    raw_value: Any = None
    error: str | None = None
    duration_ms: int = 0
    metadata: dict[str, Any] = field(default_factory=dict)


class BaseCollector(ABC):
    """Abstract base class for all V2 collectors.

    Collectors can be either adapter-based (delegating to a PlatformAdapter)
    or standalone (implementing their own connection logic).
    """

    @abstractmethod
    async def collect(self, target: str, command: str, **kwargs: Any) -> CollectResult:
        """Execute a collection command against a target.

        Args:
            target: The target hostname, IP, or object identifier.
            command: The command to execute or query to run.
            **kwargs: Additional collector-specific arguments.

        Returns:
            CollectResult with raw value or error.
        """
        ...

    def render_cmd(self, cmd_template: str, target: str, args: dict[str, Any] | None = None) -> str:
        """Render a command template by substituting placeholders.

        Replaces {target} with the target value and {args.key} with
        the corresponding argument value.

        Args:
            cmd_template: The command template string.
            target: The target value to substitute.
            args: Optional arguments dictionary.

        Returns:
            The rendered command string.
        """
        rendered = cmd_template.replace("{target}", target)
        if args:
            for key, value in args.items():
                rendered = rendered.replace(f"{{args.{key}}}", str(value))
        return rendered


class AdapterCollector(BaseCollector):
    """Collector that delegates to a V4 PlatformAdapter.

    Uses the adapter's ``execute`` method to run collection operations.
    The adapter handles all platform-specific connection and authentication.

    Usage::

        adapter = AdapterFactory.create(PlatformType.VSPHERE, config)
        collector = AdapterCollector(adapter)
        result = await collector.collect("host-01", "host.cpu")
    """

    def __init__(self, adapter: Any) -> None:
        """Initialize with a PlatformAdapter instance.

        Args:
            adapter: A V4 PlatformAdapter instance (e.g. VSphereAdapter).
        """
        self._adapter = adapter
        self._platform_type = getattr(adapter, 'platform_type', None)

    async def collect(self, target: str, command: str, **kwargs: Any) -> CollectResult:
        """Collect data via the adapter's execute method.

        Args:
            target: The target object identifier (host name, VM name, etc.).
            command: The operation ID (e.g. 'host.cpu', 'compute.vm_list').
            **kwargs: Additional parameters passed to adapter.execute().

        Returns:
            CollectResult with adapter output or error.
        """
        import time

        from app.collectors.v2.base import CollectResult

        params = dict(kwargs)
        params["target"] = target
        start = time.monotonic()

        try:
            result = await self._adapter.execute(command, params)
            duration_ms = int((time.monotonic() - start) * 1000)

            if result.success:
                return CollectResult(
                    success=True,
                    raw_value=result.data,
                    duration_ms=duration_ms,
                    metadata={"platform": str(self._platform_type)},
                )
            return CollectResult(
                success=False,
                error=result.error,
                duration_ms=duration_ms,
                metadata={"platform": str(self._platform_type)},
            )
        except Exception as e:
            duration_ms = int((time.monotonic() - start) * 1000)
            logger.error("adapter_collect_error", command=command, target=target, error=str(e))
            return CollectResult(
                success=False,
                error=str(e),
                duration_ms=duration_ms,
                metadata={"platform": str(self._platform_type)},
            )


class SSHCollector(BaseCollector):
    """Direct SSH collection for Linux/SSH-based platforms.

    Uses SREv4 credential handling. Can work standalone or with
    SSH-compatible credentials from platform config.

    Usage::

        collector = SSHCollector(username="admin", password="secret")
        result = await collector.collect("192.168.1.1", "cat /proc/loadavg")

    Or with V4 credential dict::

        creds = {"username": "root", "password": "xxx", "port": 22}
        collector = SSHCollector.from_credentials(creds)
    """

    def __init__(
        self,
        username: str = "root",
        password: str | None = None,
        key_path: str | None = None,
        port: int = 22,
        timeout_sec: int = 30,
        platform_type: str | None = None,
    ) -> None:
        self._username = username
        self._password = password
        self._key_path = key_path
        self._port = port
        self._timeout = timeout_sec
        self._platform_type = platform_type or "ssh_linux"

    @classmethod
    def from_credentials(cls, credentials: dict[str, Any]) -> SSHCollector:
        """Create collector from a V4 credential dictionary.

        Args:
            credentials: Dict with keys like 'username', 'password',
                'key_path', 'port', 'timeout_sec'.

        Returns:
            Configured SSHCollector instance.
        """
        return cls(
            username=credentials.get("username", "root"),
            password=credentials.get("password"),
            key_path=credentials.get("key_path"),
            port=credentials.get("port", 22),
            timeout_sec=credentials.get("timeout_sec", 30),
            platform_type=credentials.get("platform_type"),
        )

    async def collect(self, target: str, command: str, **kwargs: Any) -> CollectResult:
        """Execute a command on a remote host via SSH.

        Args:
            target: The hostname or IP to connect to.
            command: Command template to execute.
            **kwargs: Optional template arguments.

        Returns:
            CollectResult with stdout on success or error on failure.
        """
        import asyncio
        import time

        import structlog

        from app.collectors.v2.base import CollectResult

        logger = structlog.get_logger(__name__)
        rendered_cmd = self.render_cmd(command, target, kwargs.get("args"))
        start = time.monotonic()

        try:
            import asyncssh

            async with asyncssh.connect(
                target,
                port=self._port,
                username=self._username,
                password=self._password,
                client_keys=[self._key_path] if self._key_path else None,
                known_hosts=None,  # Security: configure known_hosts for production
                connect_timeout=self._timeout,
            ) as conn:
                result = await asyncio.wait_for(
                    conn.run(rendered_cmd, check=False),
                    timeout=self._timeout,
                )

            duration_ms = int((time.monotonic() - start) * 1000)

            if result.exit_code == 0:
                return CollectResult(
                    success=True,
                    raw_value=result.stdout.strip(),
                    duration_ms=duration_ms,
                    metadata={"platform": self._platform_type},
                )
            return CollectResult(
                success=False,
                error=result.stderr.strip() or f"Exit code {result.exit_code}",
                duration_ms=duration_ms,
                metadata={"platform": self._platform_type},
            )

        except asyncio.TimeoutError:
            duration_ms = int((time.monotonic() - start) * 1000)
            return CollectResult(
                success=False,
                error=f"SSH command timed out after {self._timeout}s",
                duration_ms=duration_ms,
                metadata={"platform": self._platform_type},
            )
        except Exception as e:
            duration_ms = int((time.monotonic() - start) * 1000)
            logger.error("ssh_collect_error", target=target, error=str(e))
            return CollectResult(
                success=False,
                error=str(e),
                duration_ms=duration_ms,
                metadata={"platform": self._platform_type},
            )

    async def test_connection(self, target: str) -> CollectResult:
        """Test SSH connectivity to a target host.

        Args:
            target: The hostname or IP to test.

        Returns:
            CollectResult indicating connectivity.
        """
        return await self.collect(target, "echo ok")
