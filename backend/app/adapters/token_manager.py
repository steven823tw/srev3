"""跨平台 Token 缓存 + 自动续期

为需要认证的平台（FusionCompute / CNware / OpenStack）提供统一的
Token 管理：内存缓存、自动续期、线程安全。

用法::

    async def my_auth() -> str:
        resp = await http_client.post("/auth", json={...})
        return resp["body"]["token"]

    tm = TokenManager(my_auth, ttl_seconds=600, refresh_before_seconds=60)
    token = await tm.get_token()
"""
from __future__ import annotations

import asyncio
import time
from typing import Callable

import structlog

logger = structlog.get_logger(__name__)

# authenticate_fn 类型：异步返回 token 字符串
AuthenticateFn = Callable[[], "asyncio.Future[str] | asyncio.coroutine | asyncio.Task[str]"]


class TokenManager:
    """跨平台 Token 缓存 + 自动续期。

    特性：
    - asyncio.Lock 保证并发安全
    - 在 ttl 到期前 ``refresh_before_seconds`` 秒自动续期
    - 可手动 invalidate 强制下次重新获取
    """

    def __init__(
        self,
        authenticate_fn: Callable[[], "asyncio.Future[str]"],
        *,
        ttl_seconds: int = 600,
        refresh_before_seconds: int = 60,
    ) -> None:
        self._authenticate_fn = authenticate_fn
        self._ttl_seconds = ttl_seconds
        self._refresh_before_seconds = refresh_before_seconds
        self._token: str | None = None
        self._acquired_at: float = 0.0
        self._lock = asyncio.Lock()
        self._log = logger.bind(component="TokenManager")

    # ------------------------------------------------------------------
    # 内部逻辑
    # ------------------------------------------------------------------

    def _needs_refresh(self) -> bool:
        """判断当前 token 是否需要续期。"""
        if self._token is None:
            return True
        elapsed = time.monotonic() - self._acquired_at
        return elapsed > (self._ttl_seconds - self._refresh_before_seconds)

    # ------------------------------------------------------------------
    # 公开接口
    # ------------------------------------------------------------------

    async def get_token(self) -> str:
        """获取有效 token，必要时自动续期。"""
        if not self._needs_refresh():
            return self._token  # type: ignore[return-value]

        async with self._lock:
            # 双重检查：等待锁期间可能已被其他协程刷新
            if not self._needs_refresh():
                return self._token  # type: ignore[return-value]

            self._log.info("token_refreshing")
            try:
                token = await self._authenticate_fn()
            except Exception as exc:
                self._log.error("token_refresh_failed", error=str(exc))
                if self._token is not None:
                    # 旧 token 仍可用，降级返回
                    self._log.warning("token_refresh_failed_using_stale")
                    return self._token
                raise

            self._token = token
            self._acquired_at = time.monotonic()
            self._log.info("token_refreshed", ttl_seconds=self._ttl_seconds)
            return self._token

    async def invalidate(self) -> None:
        """使当前 token 失效，下次 get_token 将重新获取。"""
        async with self._lock:
            self._token = None
            self._acquired_at = 0.0
            self._log.info("token_invalidated")

    @property
    def is_valid(self) -> bool:
        """当前 token 是否仍在有效期内（未触发续期阈值）。"""
        return self._token is not None and not self._needs_refresh()
