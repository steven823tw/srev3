"""V2 API Collector — REST API collection for SREv4 platforms.

Supports platforms that expose REST APIs:
- FusionCompute (Huawei)
- CNware (H3C)
- OpenStack

The 'command' field uses a simple "METHOD /path" format::

    "GET /service/domain/vm"
    "POST /auth/login"  (body from kwargs['json'])
    "GET /v2.0/servers/detail"  (OpenStack)

Usage::

    client = PlatformHTTPClient("https://fusioncompute.example.com:8443")
    collector = APICollector(http_client=client, platform_type="fusioncompute")
    result = await collector.collect("", "GET /service/domain/vm")
"""
from __future__ import annotations

import time
from typing import Any

import structlog

from app.collectors.v2.base import BaseCollector, CollectResult

logger = structlog.get_logger(__name__)


class APICollector(BaseCollector):
    """Collect data via REST API calls.

    Parses the command as "{METHOD} {path}" (e.g. "GET /service/domain/vm")
    and uses the provided PlatformHTTPClient to make the request.

    Attributes:
        http_client: A PlatformHTTPClient instance for making HTTP requests.
        platform_type: The platform type string (for metadata).
    """

    def __init__(
        self,
        http_client: Any,
        platform_type: str = "api",
        default_method: str = "GET",
    ) -> None:
        """Initialize with a PlatformHTTPClient.

        Args:
            http_client: A PlatformHTTPClient instance.
            platform_type: Platform identifier for metadata.
            default_method: Default HTTP method if command has no method prefix.
        """
        self._http_client = http_client
        self._platform_type = platform_type
        self._default_method = default_method

    @staticmethod
    def parse_command(command: str) -> tuple[str, str]:
        """Parse a "METHOD path" command string.

        Args:
            command: String like "GET /service/domain/vm" or just "/path".

        Returns:
            Tuple of (method, path).

        Examples:
            >>> APICollector.parse_command("GET /service/domain/vm")
            ('GET', '/service/domain/vm')
            >>> APICollector.parse_command("/v2.0/servers")
            ('GET', '/v2.0/servers')
            >>> APICollector.parse_command("POST /auth/login")
            ('POST', '/auth/login')
        """
        parts = command.strip().split(None, 1)
        if len(parts) == 2 and parts[0].upper() in {"GET", "POST", "PUT", "DELETE", "PATCH"}:
            return parts[0].upper(), parts[1]
        # No method prefix → use default
        return "GET", command.strip()

    async def collect(self, target: str, command: str, **kwargs: Any) -> CollectResult:
        """Execute a REST API collection command.

        Args:
            target: Ignored for API collectors (target is in the URL).
                Can be used as a path prefix if provided.
            command: "METHOD path" string (e.g. "GET /service/domain/vm").
            **kwargs: Supported keys:
                - json: Request body (for POST/PUT)
                - data: Raw request body
                - params: Query parameters dict
                - headers: Extra headers dict
                - timeout: Request timeout override (seconds)

        Returns:
            CollectResult with API response body or error.
        """
        method, path = self.parse_command(command)

        # Prepend target as path prefix if given
        if target and target != "localhost":
            if not path.startswith(target):
                path = f"{target.rstrip('/')}/{path.lstrip('/')}"

        json_body = kwargs.get("json")
        data_body = kwargs.get("data")
        params = kwargs.get("params")
        headers = kwargs.get("headers")
        timeout = kwargs.get("timeout")

        start = time.monotonic()

        try:
            response = await self._http_client.request(
                method=method,
                path=path,
                json=json_body,
                data=data_body,
                params=params,
                headers=headers,
                timeout=timeout,
            )

            duration_ms = int((time.monotonic() - start) * 1000)

            if response.get("ok", False):
                return CollectResult(
                    success=True,
                    raw_value=response.get("body"),
                    duration_ms=duration_ms,
                    metadata={
                        "platform": self._platform_type,
                        "method": method,
                        "path": path,
                        "status": response.get("status"),
                    },
                )
            return CollectResult(
                success=False,
                error=f"HTTP {response.get('status')}: {str(response.get('body', ''))[:200]}",
                duration_ms=duration_ms,
                metadata={
                    "platform": self._platform_type,
                    "method": method,
                    "path": path,
                    "status": response.get("status"),
                },
            )

        except Exception as e:
            duration_ms = int((time.monotonic() - start) * 1000)
            logger.error(
                "api_collect_error",
                method=method,
                path=path,
                error=str(e),
            )
            return CollectResult(
                success=False,
                error=str(e),
                duration_ms=duration_ms,
                metadata={
                    "platform": self._platform_type,
                    "method": method,
                    "path": path,
                },
            )
