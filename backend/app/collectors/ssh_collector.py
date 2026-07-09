"""SSH collector — execute commands on remote hosts via SSH."""
from __future__ import annotations

import asyncio
import time

import structlog

from app.collectors.base import BaseCollector, CollectResult

logger = structlog.get_logger(__name__)


class SSHCollector(BaseCollector):
    """Collect data from remote hosts via SSH.

    Requires asyncssh package.  Connection parameters are passed
    at construction time so the collector can be reused for multiple
    commands against the same credential set.
    """

    def __init__(
        self,
        username: str,
        password: str | None = None,
        key_path: str | None = None,
        timeout_sec: int = 30,
    ) -> None:
        self._username = username
        self._password = password
        self._key_path = key_path
        self._timeout = timeout_sec

    async def collect(self, target: str, cmd: str, args: dict | None = None) -> CollectResult:
        """Execute a command on a remote host via SSH.

        Args:
            target: The hostname or IP to connect to.
            cmd: Command template to execute.
            args: Optional template arguments.

        Returns:
            CollectResult with stdout on success or error on failure.
        """
        rendered_cmd = self.render_cmd(cmd, target, args)
        start = time.monotonic()

        try:
            import asyncssh

            async with asyncssh.connect(
                target,
                username=self._username,
                password=self._password,
                client_keys=[self._key_path] if self._key_path else None,
                known_hosts=None,  # Security: configure known_hosts for production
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
                )
            return CollectResult(
                success=False,
                error=result.stderr.strip() or f"Exit code {result.exit_code}",
                duration_ms=duration_ms,
            )

        except asyncio.TimeoutError:
            duration_ms = int((time.monotonic() - start) * 1000)
            return CollectResult(
                success=False,
                error=f"SSH command timed out after {self._timeout}s",
                duration_ms=duration_ms,
            )
        except Exception as e:
            duration_ms = int((time.monotonic() - start) * 1000)
            return CollectResult(
                success=False,
                error=str(e),
                duration_ms=duration_ms,
            )
