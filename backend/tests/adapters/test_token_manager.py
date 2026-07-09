"""Tests for backend/app/adapters/token_manager.py

Covers TokenManager behaviour:
- authenticate_fn invoked only when needed (first call or after expiry)
- token caching prevents redundant authentication calls
- invalidation forces re-authentication
- is_valid property reflects token freshness
- stale-token fallback when refresh raises
- concurrent safety (asyncio.Lock)
"""
from __future__ import annotations

import asyncio
from unittest.mock import AsyncMock, patch

import pytest

from app.adapters.token_manager import TokenManager


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------
def make_token_manager(
    authenticate_fn=None,
    ttl_seconds: int = 600,
    refresh_before_seconds: int = 60,
) -> TokenManager:
    """Build a TokenManager with a controllable mock authenticate_fn."""
    if authenticate_fn is None:
        authenticate_fn = AsyncMock(return_value="token-abc")
    return TokenManager(
        authenticate_fn,
        ttl_seconds=ttl_seconds,
        refresh_before_seconds=refresh_before_seconds,
    )


# ---------------------------------------------------------------------------
# Basic get_token behaviour
# ---------------------------------------------------------------------------
class TestGetToken:
    """Tests for TokenManager.get_token()."""

    @pytest.mark.asyncio
    async def test_first_call_invokes_authenticate_fn(self):
        """get_token() must call authenticate_fn on the very first invocation."""
        mock_auth = AsyncMock(return_value="first-token")
        tm = make_token_manager(authenticate_fn=mock_auth)

        token = await tm.get_token()

        mock_auth.assert_awaited_once()
        assert token == "first-token"

    @pytest.mark.asyncio
    async def test_cached_token_not_called_again_before_expiry(self):
        """Subsequent get_token() calls before TTL should return the cached token without calling authenticate_fn."""
        mock_auth = AsyncMock(return_value="cached-token")
        tm = make_token_manager(authenticate_fn=mock_auth)

        t1 = await tm.get_token()
        t2 = await tm.get_token()

        mock_auth.assert_awaited_once()
        assert t1 == "cached-token"
        assert t2 == "cached-token"

    @pytest.mark.asyncio
    async def test_token_refreshes_after_expiry(self):
        """After the TTL refresh window has elapsed, get_token() should re-call authenticate_fn."""
        mock_auth = AsyncMock(side_effect=["token-1", "token-2"])
        ttl = 10
        refresh_before = 2  # refresh when elapsed > 8 s
        tm = make_token_manager(
            authenticate_fn=mock_auth,
            ttl_seconds=ttl,
            refresh_before_seconds=refresh_before,
        )

        t1 = await tm.get_token()
        assert t1 == "token-1"

        # Advance simulated monotonic time past the refresh threshold
        with patch("app.adapters.token_manager.time.monotonic") as mock_time:
            mock_time.return_value = tm._acquired_at + ttl  # elapsed = 10 > 8
            t2 = await tm.get_token()

        assert t2 == "token-2"
        assert mock_auth.await_count == 2


# ---------------------------------------------------------------------------
# invalidate()
# ---------------------------------------------------------------------------
class TestInvalidate:
    """Tests for TokenManager.invalidate()."""

    @pytest.mark.asyncio
    async def test_invalidate_forces_refresh_on_next_call(self):
        """After invalidate(), get_token() must call authenticate_fn again."""
        mock_auth = AsyncMock(side_effect=["t1", "t2"])
        tm = make_token_manager(authenticate_fn=mock_auth)

        await tm.get_token()
        assert mock_auth.await_count == 1

        await tm.invalidate()

        t2 = await tm.get_token()
        assert t2 == "t2"
        assert mock_auth.await_count == 2

    @pytest.mark.asyncio
    async def test_invalidate_resets_internal_state(self):
        """invalidate() should reset the internal token and acquired_at timestamp."""
        tm = make_token_manager()
        await tm.get_token()
        assert tm._token is not None

        await tm.invalidate()

        assert tm._token is None
        assert tm._acquired_at == 0.0


# ---------------------------------------------------------------------------
# is_valid property
# ---------------------------------------------------------------------------
class TestIsValid:
    """Tests for the is_valid property."""

    @pytest.mark.asyncio
    async def test_is_valid_false_when_no_token(self):
        """is_valid should be False right after construction, before any get_token call."""
        tm = make_token_manager()
        assert tm.is_valid is False

    @pytest.mark.asyncio
    async def test_is_valid_true_right_after_get_token(self):
        """After getting a fresh token, is_valid should be True."""
        tm = make_token_manager(ttl_seconds=600, refresh_before_seconds=60)
        await tm.get_token()
        assert tm.is_valid is True

    @pytest.mark.asyncio
    async def test_is_valid_false_after_invalidate(self):
        """After invalidation, is_valid should return False."""
        tm = make_token_manager()
        await tm.get_token()
        await tm.invalidate()
        assert tm.is_valid is False

    @pytest.mark.asyncio
    async def test_is_valid_false_after_ttl_expires(self):
        """When the acquired_at timestamp indicates the refresh threshold has passed, is_valid should be False."""
        tm = make_token_manager(ttl_seconds=10, refresh_before_seconds=2)
        await tm.get_token()

        # Patch time to sit just past the refresh threshold (elapsed = 9 > 8)
        with patch("app.adapters.token_manager.time.monotonic", return_value=tm._acquired_at + 9):
            assert tm.is_valid is False


# ---------------------------------------------------------------------------
# Stale-token fallback on authenticate_fn failure
# ---------------------------------------------------------------------------
class TestStaleFallback:
    """Tests for the 'raise vs. stale token' fallback logic."""

    @pytest.mark.asyncio
    async def test_failure_with_no_cached_token_raises(self):
        """If authenticate_fn raises on first call and there is no cached token, the exception propagates."""
        mock_auth = AsyncMock(side_effect=ConnectionError("auth service down"))
        tm = make_token_manager(authenticate_fn=mock_auth)

        with pytest.raises(ConnectionError, match="auth service down"):
            await tm.get_token()

    @pytest.mark.asyncio
    async def test_failure_with_cached_token_returns_stale(self):
        """If authenticate_fn raises but a cached token exists (_token is still set),
        get_token() should return the stale token instead of raising.

        The stale fallback only triggers when _needs_refresh() is True AND _token is not None.
        We manipulate acquired_at to force expiry while keeping _token populated.
        """
        call_count = 0

        async def fake_auth():
            nonlocal call_count
            call_count += 1
            if call_count == 1:
                return "original-token"
            raise ConnectionError("refresh failed")

        tm = make_token_manager(
            authenticate_fn=fake_auth,
            ttl_seconds=10,
            refresh_before_seconds=2,
        )

        t1 = await tm.get_token()
        assert t1 == "original-token"

        # Pretend enough time has passed that _needs_refresh() returns True,
        # but do NOT invalidate (keeping _token set for the fallback)
        tm._acquired_at = tm._acquired_at - (tm._ttl_seconds - tm._refresh_before_seconds + 1)

        # Second call: authenticate_fn raises → stale-token fallback returns original token
        t2 = await tm.get_token()
        assert t2 == "original-token"

    @pytest.mark.asyncio
    async def test_invalidate_then_failure_raises_because_no_stale(self):
        """After invalidate(), the next refresh failure must raise because there is no stale token to fall back to."""
        mock_auth = AsyncMock(side_effect=["t1", ConnectionError("boom")])
        tm = make_token_manager(authenticate_fn=mock_auth)

        await tm.get_token()
        await tm.invalidate()

        with pytest.raises(ConnectionError, match="boom"):
            await tm.get_token()


# ---------------------------------------------------------------------------
# Concurrent safety
# ---------------------------------------------------------------------------
class TestConcurrentSafety:
    """Tests that concurrent get_token() calls do not cause duplicate authentication."""

    @pytest.mark.asyncio
    async def test_concurrent_get_token_calls_only_authenticate_once(self):
        """Many concurrent coroutines requesting a token should result in exactly one authenticate_fn call."""
        call_count = 0

        async def slow_auth():
            nonlocal call_count
            call_count += 1
            # Yield so multiple coroutines can enter before the first one finishes
            await asyncio.sleep(0.05)
            return f"shared-token-{call_count}"

        tm = make_token_manager(authenticate_fn=slow_auth)

        # Fire 10 concurrent get_token calls
        tokens = await asyncio.gather(*[tm.get_token() for _ in range(10)])

        # authenticate_fn must have been called exactly once
        assert call_count == 1
        # All coroutines should receive the same token
        assert all(t == tokens[0] for t in tokens)

    @pytest.mark.asyncio
    async def test_concurrent_get_token_after_invalidate(self):
        """After invalidate(), 10 concurrent callers should trigger exactly one refresh."""
        call_count = 0

        async def counting_auth():
            nonlocal call_count
            call_count += 1
            await asyncio.sleep(0.05)
            return f"token-{call_count}"

        tm = make_token_manager(authenticate_fn=counting_auth)

        await tm.get_token()
        assert call_count == 1

        await tm.invalidate()

        tokens = await asyncio.gather(*[tm.get_token() for _ in range(10)])
        # Only one additional authentication should have happened
        assert call_count == 2
        assert all(t == tokens[0] for t in tokens)
