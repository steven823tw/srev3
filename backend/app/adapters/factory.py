"""SREv4 适配器工厂

提供 :class:`AdapterFactory` 的 ``register`` / ``create`` /
``health_check_all`` / ``list_available`` 四项能力。

用法::

    from app.adapters.factory import AdapterFactory
    from app.platforms import PlatformType

    # 注册适配器（通常在适配器模块底部调用）
    AdapterFactory.register(PlatformType.VSPHERE, VSphereAdapter)

    # 创建适配器实例
    adapter = AdapterFactory.create(PlatformType.VSPHERE, {"host": "...", "port": 443})

    # 批量健康检查
    report = await AdapterFactory.health_check_all()

    # 查看已注册平台列表
    platforms = AdapterFactory.list_available()
"""
from __future__ import annotations

from typing import Any

import structlog

from app.platforms import AdapterResult, PlatformAdapter, PlatformType

logger = structlog.get_logger(__name__)


class AdapterFactory:
    """SREv4 适配器工厂。

    维护 :class:`PlatformType` → 适配器类的映射，提供：
    - :meth:`register`: 注册适配器
    - :meth:`create`: 实例化适配器
    - :meth:`health_check_all`: 对所有已注册适配器批量探测连通性
    - :meth:`list_available`: 列出已注册的平台标识符
    """

    _registry: dict[PlatformType, type[PlatformAdapter]] = {}

    # ------------------------------------------------------------------
    # 注册
    # ------------------------------------------------------------------

    @classmethod
    def register(
        cls,
        platform_type: PlatformType,
        adapter_cls: type[PlatformAdapter],
    ) -> None:
        """注册适配器类。

        Args:
            platform_type: 平台类型枚举。
            adapter_cls: 适配器类（必须是 ``PlatformAdapter`` 子类）。

        Raises:
            TypeError: 如果 adapter_cls 不是 PlatformAdapter 子类。
        """
        if not issubclass(adapter_cls, PlatformAdapter):
            raise TypeError(
                f"{adapter_cls.__name__} 必须是 PlatformAdapter 的子类"
            )
        cls._registry[platform_type] = adapter_cls
        logger.info(
            "adapter_registered_v4",
            platform=platform_type.value,
            cls=adapter_cls.__name__,
        )

    # ------------------------------------------------------------------
    # 创建
    # ------------------------------------------------------------------

    @classmethod
    def create(
        cls,
        platform_type: PlatformType,
        config: dict[str, Any] | None = None,
    ) -> PlatformAdapter:
        """创建适配器实例。

        Args:
            platform_type: 平台类型枚举。
            config: 适配器配置字典。

        Returns:
            对应平台的适配器实例。

        Raises:
            ValueError: 如果该平台没有注册的适配器。
        """
        adapter_cls = cls._registry.get(platform_type)
        if adapter_cls is None:
            available = [p.value for p in cls._registry]
            raise ValueError(
                f"未找到平台 '{platform_type.value}' 的适配器。"
                f"已注册平台: {available}"
            )
        instance = adapter_cls(config=config)
        logger.info(
            "adapter_created_v4",
            platform=platform_type.value,
            cls=adapter_cls.__name__,
        )
        return instance

    # ------------------------------------------------------------------
    # 健康检查
    # ------------------------------------------------------------------

    @classmethod
    async def health_check_all(
        cls,
    ) -> dict[str, dict[str, Any]]:
        """对所有已注册适配器批量执行 ``test_connection``。

        注意：创建实例时使用空配置，仅用于连通性探测。
        生产场景下各适配器应通过实际平台配置实例化。

        Returns:
            ``{platform_type_str: {"success": bool, "error"?: str, "data"?: dict}}``
        """
        report: dict[str, dict[str, Any]] = {}
        for platform_type, adapter_cls in cls._registry.items():
            platform_key = platform_type.value
            try:
                instance = adapter_cls(config={})
                result: AdapterResult = await instance.test_connection()
                report[platform_key] = {
                    "success": result.success,
                    "data": result.data,
                    "duration_ms": result.duration_ms,
                }
                if not result.success:
                    report[platform_key]["error"] = result.error
            except Exception as exc:
                logger.error(
                    "health_check_failed",
                    platform=platform_key,
                    error=str(exc),
                )
                report[platform_key] = {
                    "success": False,
                    "error": str(exc),
                }
        return report

    # ------------------------------------------------------------------
    # 查询
    # ------------------------------------------------------------------

    @classmethod
    def list_available(cls) -> list[str]:
        """列出所有已注册的平台标识符（小写字符串）。"""
        return [p.value for p in cls._registry]

    @classmethod
    def list_platform_types(cls) -> list[PlatformType]:
        """列出所有已注册的 PlatformType 枚举。"""
        return list(cls._registry.keys())

    @classmethod
    def is_registered(cls, platform_type: PlatformType) -> bool:
        """判断某平台是否已注册。"""
        return platform_type in cls._registry
