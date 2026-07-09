"""Tests for backend/app/adapters/task_poller.py

Covers TaskPoller.poll() behaviour:
- successful completion when is_done returns True
- error detection when is_error returns True
- timeout when deadline is exceeded
- progress_fn callback is invoked with each poll response
- exponential backoff between polls
- custom interval / backoff / max_interval parameters
"""
from __future__ import annotations

import asyncio
from unittest.mock import AsyncMock, MagicMock, call, patch

import pytest

from app.adapters.task_poller import TaskPoller, TaskSpec


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------
def make_spec(
    task_id: str = "task-123",
    poll_fn=None,
    is_done=None,
    is_error=None,
    get_result=None,
    progress_fn=None,
) -> TaskSpec:
    """Build a TaskSpec with sensible defaults for testing."""
    if poll_fn is None:
        poll_fn = AsyncMock()
    if is_done is None:
        is_done = lambda r: r.get("status") == "completed"
    if is_error is None:
        is_error = lambda r: r.get("status") == "failed"
    return TaskSpec(
        task_id=task_id,
        poll_fn=poll_fn,
        is_done=is_done,
        is_error=is_error,
        get_result=get_result,
        progress_fn=progress_fn,
    )


# ---------------------------------------------------------------------------
# Successful completion
# ---------------------------------------------------------------------------
class TestPollSuccess:
    """Tests for TaskPoller.poll() when the task completes successfully."""

    @pytest.mark.asyncio
    async def test_poll_returns_completed_on_first_try(self):
        """If the first poll response indicates completion, poll() should return immediately with status='completed'."""
        spec = make_spec(
            poll_fn=AsyncMock(return_value={"status": "completed", "result": "ok"}),
        )

        result = await TaskPoller.poll(spec, timeout=300, interval=0.01)

        assert result["status"] == "completed"
        assert result["task_id"] == "task-123"
        assert result["result"] == {"status": "completed", "result": "ok"}

    @pytest.mark.asyncio
    async def test_poll_applies_get_result_extractor(self):
        """When get_result is provided, the returned result should be the extracted value, not the raw response."""
        spec = make_spec(
            poll_fn=AsyncMock(return_value={"status": "completed", "data": {"vm_id": "vm-99"}}),
            get_result=lambda r: r["data"],
        )

        result = await TaskPoller.poll(spec, timeout=300, interval=0.01)

        assert result["status"] == "completed"
        assert result["result"] == {"vm_id": "vm-99"}

    @pytest.mark.asyncio
    async def test_poll_retries_until_done(self):
        """poll() should keep calling poll_fn until is_done returns True."""
        responses = [
            {"status": "running", "progress": 30},
            {"status": "running", "progress": 70},
            {"status": "completed", "result": "done"},
        ]
        poll_fn = AsyncMock(side_effect=responses)
        spec = make_spec(poll_fn=poll_fn)

        result = await TaskPoller.poll(spec, timeout=300, interval=0.01)

        assert result["status"] == "completed"
        assert poll_fn.call_count == 3


# ---------------------------------------------------------------------------
# Error detection
# ---------------------------------------------------------------------------
class TestPollError:
    """Tests for TaskPoller.poll() when the task enters an error state."""

    @pytest.mark.asyncio
    async def test_poll_returns_failed_when_is_error_true(self):
        """If is_error returns True for a response, poll() should return status='failed'."""
        spec = make_spec(
            poll_fn=AsyncMock(return_value={"status": "failed", "error": "disk full"}),
        )

        result = await TaskPoller.poll(spec, timeout=300, interval=0.01)

        assert result["status"] == "failed"
        assert result["task_id"] == "task-123"
        assert "disk full" in result["error"]

    @pytest.mark.asyncio
    async def test_poll_stops_on_error_before_completion(self):
        """is_error should be checked after is_done; if both are False the poller continues."""
        responses = [
            {"status": "running"},
            {"status": "failed", "error": "timeout"},
        ]
        spec = make_spec(poll_fn=AsyncMock(side_effect=responses))

        result = await TaskPoller.poll(spec, timeout=300, interval=0.01)

        assert result["status"] == "failed"


# ---------------------------------------------------------------------------
# Timeout
# ---------------------------------------------------------------------------
class TestPollTimeout:
    """Tests for TaskPoller.poll() when the task does not complete within the timeout."""

    @pytest.mark.asyncio
    async def test_poll_returns_timeout_when_deadline_exceeded(self):
        """If the deadline passes before is_done or is_error trigger, poll() should return status='timeout'."""
        spec = make_spec(
            poll_fn=AsyncMock(return_value={"status": "running"}),
        )

        result = await TaskPoller.poll(spec, timeout=0.05, interval=0.01, backoff=1.0)

        assert result["status"] == "timeout"
        assert result["task_id"] == "task-123"
        assert "did not complete" in result["error"]

    @pytest.mark.asyncio
    async def test_poll_timeout_includes_last_error(self):
        """If a poll_fn exception occurred before timeout, the error message should be included in the timeout response."""
        call_count = 0

        async def flaky_poll(tid):
            nonlocal call_count
            call_count += 1
            if call_count == 1:
                raise ConnectionError("network blip")
            return {"status": "running"}

        spec = make_spec(poll_fn=flaky_poll)

        result = await TaskPoller.poll(spec, timeout=0.05, interval=0.01, backoff=1.0)

        assert result["status"] == "timeout"
        assert "network blip" in result["error"]


# ---------------------------------------------------------------------------
# progress_fn callback
# ---------------------------------------------------------------------------
class TestProgressFn:
    """Tests for the progress_fn callback parameter."""

    @pytest.mark.asyncio
    async def test_progress_fn_called_with_each_response(self):
        """progress_fn should be called once per poll response with the response dict."""
        responses = [
            {"status": "running", "progress": 25},
            {"status": "running", "progress": 50},
            {"status": "completed", "progress": 100},
        ]
        poll_fn = AsyncMock(side_effect=responses)
        progress_fn = MagicMock()
        spec = make_spec(poll_fn=poll_fn, progress_fn=progress_fn)

        await TaskPoller.poll(spec, timeout=300, interval=0.01)

        assert progress_fn.call_count == 3
        progress_fn.assert_any_call({"status": "running", "progress": 25})
        progress_fn.assert_any_call({"status": "completed", "progress": 100})

    @pytest.mark.asyncio
    async def test_progress_fn_exception_does_not_break_polling(self):
        """If progress_fn raises, polling should continue unaffected."""
        responses = [
            {"status": "running", "progress": 10},
            {"status": "completed"},
        ]
        poll_fn = AsyncMock(side_effect=responses)

        def bad_progress(r):
            raise RuntimeError("progress callback crashed")

        spec = make_spec(poll_fn=poll_fn, progress_fn=bad_progress)

        result = await TaskPoller.poll(spec, timeout=300, interval=0.01)

        assert result["status"] == "completed"


# ---------------------------------------------------------------------------
# Exponential backoff
# ---------------------------------------------------------------------------
class TestExponentialBackoff:
    """Tests for the exponential backoff behaviour between polls."""

    @pytest.mark.asyncio
    async def test_interval_increases_with_backoff_multiplier(self):
        """The interval between successive polls should be multiplied by the backoff factor, capped at max_interval."""
        responses = [{"status": "running"}] * 5 + [{"status": "completed"}]
        poll_fn = AsyncMock(side_effect=responses)

        with patch("app.adapters.task_poller.asyncio.sleep", new_callable=AsyncMock) as mock_sleep:
            spec = make_spec(poll_fn=poll_fn)
            await TaskPoller.poll(
                spec,
                timeout=300,
                interval=1.0,
                backoff=2.0,
                max_interval=5.0,
            )

        # Extract the sleep durations
        sleep_durations = [c.args[0] for c in mock_sleep.call_args_list]
        # Expected: 1.0, 2.0, 4.0, 5.0 (capped), 5.0 (capped)
        assert sleep_durations[0] == 1.0
        assert sleep_durations[1] == 2.0
        assert sleep_durations[2] == 4.0
        # After 4.0 * 2.0 = 8.0 > max_interval=5.0, so capped at 5.0
        assert sleep_durations[3] == 5.0
        assert sleep_durations[4] == 5.0

    @pytest.mark.asyncio
    async def test_custom_interval_and_backoff(self):
        """Custom interval, backoff, and max_interval values should be respected."""
        responses = [{"status": "running"}] * 3 + [{"status": "completed"}]
        poll_fn = AsyncMock(side_effect=responses)

        with patch("app.adapters.task_poller.asyncio.sleep", new_callable=AsyncMock) as mock_sleep:
            spec = make_spec(poll_fn=poll_fn)
            await TaskPoller.poll(
                spec,
                timeout=300,
                interval=0.5,
                backoff=3.0,
                max_interval=2.0,
            )

        sleep_durations = [c.args[0] for c in mock_sleep.call_args_list]
        # 0.5, then min(0.5*3, 2.0)=1.5, then min(1.5*3, 2.0)=2.0
        assert sleep_durations[0] == 0.5
        assert sleep_durations[1] == 1.5
        assert sleep_durations[2] == 2.0
