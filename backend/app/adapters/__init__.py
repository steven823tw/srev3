"""SREv4 适配器框架

提供跨平台基础设施操作的统一 HTTP / Token / 轮询 / 标准化能力。
所有公开子模块的类均通过本模块可直接导入。
"""
from __future__ import annotations

from app.adapters.http_client import PlatformHTTPClient
from app.adapters.token_manager import TokenManager
from app.adapters.task_poller import TaskPoller, TaskSpec
from app.adapters.normalize import (
    NormalizedVM,
    NormalizedHost,
    NormalizedDatastore,
    STATUS_MAP,
    normalize_status,
    STATUS_RUNNING,
    STATUS_STOPPED,
    STATUS_SUSPENDED,
    STATUS_ERROR,
    STATUS_UNKNOWN,
    STATUS_MAINTENANCE,
    STATUS_CREATING,
    STATUS_DELETING,
    STATUS_MIGRATING,
    STATUS_RESIZING,
    STATUS_REBUILDING,
    STATUS_PAUSED,
    STATUS_SHELVED,
    STATUS_RESCUED,
    STATUS_RESUMED,
)
from app.adapters.factory import AdapterFactory

__all__ = [
    "PlatformHTTPClient",
    "TokenManager",
    "TaskPoller",
    "TaskSpec",
    "NormalizedVM",
    "NormalizedHost",
    "NormalizedDatastore",
    "STATUS_MAP",
    "normalize_status",
    # 统一状态常量
    "STATUS_RUNNING",
    "STATUS_STOPPED",
    "STATUS_SUSPENDED",
    "STATUS_ERROR",
    "STATUS_UNKNOWN",
    "STATUS_MAINTENANCE",
    "STATUS_CREATING",
    "STATUS_DELETING",
    "STATUS_MIGRATING",
    "STATUS_RESIZING",
    "STATUS_REBUILDING",
    "STATUS_PAUSED",
    "STATUS_SHELVED",
    "STATUS_RESCUED",
    "STATUS_RESUMED",
    "AdapterFactory",
]
