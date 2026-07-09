"""统一 HTTP 客户端

为所有平台适配器提供统一的异步 HTTP 调用能力，内置：
- 指数退避重试（仅 5xx / 连接错误）
- 可配置超时（连接超时 + 总超时）
- SSL 证书验证开关
- 结构化请求日志（方法 / 路径 / 状态码 / 耗时 / 截断 body）
"""
from __future__ import annotations

import time
from typing import Any

import aiohttp
import structlog

logger = structlog.get_logger(__name__)

# 触发重试的 HTTP 状态码
_RETRYABLE_STATUS_CODES = {500, 502, 503, 504}
# 触发重试的异常类型
_RETRYABLE_EXCEPTIONS = (
    aiohttp.ClientConnectionError,
    aiohttp.ServerDisconnectedError,
    aiohttp.ClientOSError,
    TimeoutError,
    ConnectionError,
)
# 日志 body 最大长度
_MAX_LOG_BODY_BYTES = 2048


class PlatformHTTPClient:
    """统一 HTTP 客户端：重试 / 超时 / SSL / 日志。

    用法::

        client = PlatformHTTPClient("https://vcenter.example.com", verify_ssl=False)
        await client.set_auth_header("Authorization", "Bearer <token>")
        resp = await client.get("/api/vcenter/vm")
        await client.close()
    """

    def __init__(
        self,
        base_url: str,
        *,
        verify_ssl: bool = True,
        timeout: int = 30,
        max_retries: int = 3,
        headers: dict[str, str] | None = None,
    ) -> None:
        self._base_url = base_url.rstrip("/")
        self._verify_ssl = verify_ssl
        self._timeout = timeout
        self._max_retries = max_retries
        self._default_headers = headers or {}
        self._session: aiohttp.ClientSession | None = None
        self._log = logger.bind(base_url=self._base_url)

    # ------------------------------------------------------------------
    # 内部辅助
    # ------------------------------------------------------------------

    def _get_session(self) -> aiohttp.ClientSession:
        if self._session is None or self._session.closed:
            ssl_context = None
            if not self._verify_ssl:
                import ssl

                ssl_context = ssl.create_default_context()
                ssl_context.check_hostname = False
                ssl_context.verify_mode = ssl.CERT_NONE

            timeout = aiohttp.ClientTimeout(
                connect=10,
                total=self._timeout,
            )
            connector = aiohttp.TCPConnector(ssl=ssl_context)
            self._session = aiohttp.ClientSession(
                base_url=self._base_url,
                timeout=timeout,
                connector=connector,
                headers=self._default_headers,
            )
        return self._session

    @staticmethod
    def _truncate_body(body: Any) -> str:
        """将 body 截断到 _MAX_LOG_BODY_BYTES 字节以内。"""
        if body is None:
            return ""
        text = str(body)
        encoded = text.encode("utf-8", errors="replace")
        if len(encoded) <= _MAX_LOG_BODY_BYTES:
            return text
        return text[: _MAX_LOG_BODY_BYTES // 2] + "...[truncated]"

    async def _request_once(
        self,
        method: str,
        path: str,
        *,
        headers: dict[str, str] | None = None,
        json: Any = None,
        data: Any = None,
        params: dict[str, Any] | None = None,
        timeout: int | None = None,
    ) -> aiohttp.ClientResponse:
        session = self._get_session()
        req_timeout = None
        if timeout is not None:
            req_timeout = aiohttp.ClientTimeout(connect=10, total=timeout)
        return await session.request(
            method,
            path,
            headers=headers,
            json=json,
            data=data,
            params=params,
            timeout=req_timeout,
        )

    async def request(
        self,
        method: str,
        path: str,
        *,
        headers: dict[str, str] | None = None,
        json: Any = None,
        data: Any = None,
        params: dict[str, Any] | None = None,
        timeout: int | None = None,
    ) -> dict[str, Any]:
        """发起 HTTP 请求，带重试与日志。

        Returns:
            包含 status / headers / body 的字典。
        """
        last_exc: Exception | None = None

        for attempt in range(1, self._max_retries + 1):
            start = time.monotonic()
            try:
                resp = await self._request_once(
                    method,
                    path,
                    headers=headers,
                    json=json,
                    data=data,
                    params=params,
                    timeout=timeout,
                )
                duration_ms = int((time.monotonic() - start) * 1000)

                # 读取响应体
                try:
                    body = await resp.json(content_type=None)
                except Exception:
                    body = await resp.text()

                self._log.info(
                    "http_request",
                    method=method.upper(),
                    path=path,
                    status=resp.status,
                    duration_ms=duration_ms,
                    attempt=attempt,
                    body_preview=self._truncate_body(body),
                )

                # 5xx 触发重试
                if resp.status in _RETRYABLE_STATUS_CODES and attempt < self._max_retries:
                    wait = min(2 ** (attempt - 1), 10)
                    self._log.warning(
                        "http_retryable_status",
                        status=resp.status,
                        attempt=attempt,
                        wait_seconds=wait,
                    )
                    await aiohttp.sleep(wait)  # type: ignore[union-attr]
                    continue

                return {
                    "status": resp.status,
                    "headers": dict(resp.headers),
                    "body": body,
                    "ok": resp.status < 400,
                }

            except _RETRYABLE_EXCEPTIONS as exc:
                last_exc = exc
                duration_ms = int((time.monotonic() - start) * 1000)
                if attempt < self._max_retries:
                    wait = min(2 ** (attempt - 1), 10)
                    self._log.warning(
                        "http_retryable_error",
                        error=str(exc),
                        attempt=attempt,
                        wait_seconds=wait,
                        duration_ms=duration_ms,
                    )
                    await aiohttp.sleep(wait)  # type: ignore[union-attr]
                else:
                    self._log.error(
                        "http_request_failed",
                        error=str(exc),
                        duration_ms=duration_ms,
                        attempts=attempt,
                    )
            except Exception as exc:
                duration_ms = int((time.monotonic() - start) * 1000)
                self._log.error(
                    "http_request_unexpected_error",
                    error=str(exc),
                    duration_ms=duration_ms,
                )
                raise

        # 重试耗尽
        raise last_exc  # type: ignore[misc]

    # ------------------------------------------------------------------
    # 便捷方法
    # ------------------------------------------------------------------

    async def get(
        self,
        path: str,
        *,
        headers: dict[str, str] | None = None,
        params: dict[str, Any] | None = None,
        timeout: int | None = None,
    ) -> dict[str, Any]:
        return await self.request("GET", path, headers=headers, params=params, timeout=timeout)

    async def post(
        self,
        path: str,
        *,
        headers: dict[str, str] | None = None,
        json: Any = None,
        data: Any = None,
        params: dict[str, Any] | None = None,
        timeout: int | None = None,
    ) -> dict[str, Any]:
        return await self.request("POST", path, headers=headers, json=json, data=data, params=params, timeout=timeout)

    async def put(
        self,
        path: str,
        *,
        headers: dict[str, str] | None = None,
        json: Any = None,
        data: Any = None,
        params: dict[str, Any] | None = None,
        timeout: int | None = None,
    ) -> dict[str, Any]:
        return await self.request("PUT", path, headers=headers, json=json, data=data, params=params, timeout=timeout)

    async def delete(
        self,
        path: str,
        *,
        headers: dict[str, str] | None = None,
        params: dict[str, Any] | None = None,
        timeout: int | None = None,
    ) -> dict[str, Any]:
        return await self.request("DELETE", path, headers=headers, params=params, timeout=timeout)

    # ------------------------------------------------------------------
    # 认证辅助
    # ------------------------------------------------------------------

    async def set_auth_header(self, name: str, value: str) -> None:
        """设置认证头（在 session 上持久化）。"""
        session = self._get_session()
        session._default_headers[name] = value  # type: ignore[union-attr]
        self._log.debug("auth_header_set", header=name)

    # ------------------------------------------------------------------
    # 生命周期
    # ------------------------------------------------------------------

    async def close(self) -> None:
        """关闭底层 aiohttp session。"""
        if self._session and not self._session.closed:
            await self._session.close()
            self._log.debug("http_client_closed")
