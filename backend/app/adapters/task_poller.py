"""异步任务轮询器

为长时间运行的平台操作（VM 迁移 / 镜像导入 / 快照创建等）提供
统一的指数退避轮询接口。

用法::

    spec = TaskSpec(
        task_id="migrate-123",
        poll_fn=lambda tid: http_client.get(f"/tasks/{tid}"),
        is_done=lambda r: r["body"]["status"] == "completed",
        is_error=lambda r: r["body"]["status"] == "failed",
        get_result=lambda r: r["body"]["result"],
        progress_fn=lambda r: r["body"].get("progress", 0),
    )
    result = await TaskPoller.poll(spec, timeout=300)
"""
from __future__ import annotations

import asyncio
import time
from dataclasses import dataclass, field
from typing import Any, Callable

import structlog

logger = structlog.get_logger(__name__)

# poll_fn / is_done / is_error / get_result / progress_fn 类型别名
PollFn = Callable[[str], "asyncio.Future[dict[str, Any]]"]
ResponsePredicate = Callable[[dict[str, Any]], bool]
ResultExtractor = Callable[[dict[str, Any]], Any]
ProgressFn = Callable[[dict[str, Any]], float]


@dataclass
class TaskSpec:
    """任务轮询规格。

    Attributes:
        task_id: 平台返回的任务 ID。
        poll_fn: 异步函数，接收 task_id 返回平台响应 dict。
        is_done: 判断响应是否表示任务已完成。
        is_error: 判断响应是否表示任务出错（可选）。
        get_result: 从最终响应中提取结果数据（可选）。
        progress_fn: 从响应中提取进度 0-100（可选）。
    """

    task_id: str
    poll_fn: PollFn
    is_done: ResponsePredicate
    is_error: ResponsePredicate | None = None
    get_result: ResultExtractor | None = None
    progress_fn: ProgressFn | None = None


@dataclass
class TaskPoller:
    """静态轮询器，提供 :meth:`poll` 类方法。"""

    @staticmethod
    async def poll(
        spec: TaskSpec,
        *,
        timeout: float = 300.0,
        interval: float = 2.0,
        backoff: float = 1.5,
        max_interval: float = 30.0,
    ) -> dict[str, Any]:
        """轮询任务直到完成 / 失败 / 超时。

        Args:
            spec: 任务规格。
            timeout: 总超时秒数（默认 300s）。
            interval: 初始轮询间隔秒数。
            backoff: 退避乘数。
            max_interval: 最大轮询间隔秒数上限。

        Returns:
            ``{"status": "completed"|"failed"|"timeout", "task_id": str, "result"?: Any, "error"?: str}``
        """
        log = logger.bind(task_id=spec.task_id)
        deadline = time.monotonic() + timeout
        current_interval = interval
        last_error: str | None = None

        while time.monotonic() < deadline:
            try:
                response = await spec.poll_fn(spec.task_id)
            except Exception as exc:
                last_error = str(exc)
                log.warning("task_poll_error", error=last_error)
                await asyncio.sleep(current_interval)
                current_interval = min(current_interval * backoff, max_interval)
                continue

            # 进度日志
            if spec.progress_fn is not None:
                try:
                    progress = spec.progress_fn(response)
                    log.info("task_progress", progress=progress)
                except Exception:
                    pass

            # 检查完成
            if spec.is_done(response):
                result = response
                if spec.get_result is not None:
                    try:
                        result = spec.get_result(response)
                    except Exception as exc:
                        log.warning("task_get_result_failed", error=str(exc))
                log.info("task_completed")
                return {
                    "status": "completed",
                    "task_id": spec.task_id,
                    "result": result,
                }

            # 检查错误
            if spec.is_error is not None:
                try:
                    if spec.is_error(response):
                        log.error("task_failed", response=response)
                        return {
                            "status": "failed",
                            "task_id": spec.task_id,
                            "error": str(response),
                        }
                except Exception:
                    pass

            # 等待下一轮
            await asyncio.sleep(current_interval)
            current_interval = min(current_interval * backoff, max_interval)

        # 超时
        log.error("task_poll_timeout", timeout=timeout, last_error=last_error)
        return {
            "status": "timeout",
            "task_id": spec.task_id,
            "error": last_error or f"Task did not complete within {timeout}s",
        }
