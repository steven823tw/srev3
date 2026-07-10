# -*- coding: utf-8 -*-
"""SREv4 Platform Service — 适配器框架驱动的平台管理服务

- 通过 ``AdapterFactory`` 按需实例化对应平台的适配器
- 密码通过 ``CredentialManager``（AES-256-GCM）加密存储于本地数据库
- 所有 IO / SDK 阻塞调用包装在 ``asyncio.to_thread`` 内
- 返回纯字典（而非 ORM 对象），方便 API 层序列化

使用方式::

    svc = PlatformService(session)
    platforms = await svc.list_platforms()
"""
from __future__ import annotations

import asyncio
import time
from datetime import datetime, timezone
from types import SimpleNamespace
from typing import Any

import structlog
from sqlalchemy import select

from app.adapters.factory import AdapterFactory
from app.core.credentials import get_credential_manager
from app.models.asset import Asset, AssetStatus, AssetType, Platform
from app.models.platform import PlatformRecord
from app.platforms import AdapterResult, PlatformType
from app.platforms.factory import get_adapter

logger = structlog.get_logger(__name__)


class PlatformService:
    """SREv4 平台管理服务 — 使用适配器框架。

    通过 ``AdapterFactory`` 按需实例化对应平台的适配器，
    所有敏感凭据统一由 ``CredentialManager`` 加解密。
    """

    def __init__(self, session) -> None:
        self._session = session
        self._credential_manager = get_credential_manager()

    # ------------------------------------------------------------------
    # 公开 API（每个方法对应一个 /api/v1/platforms 端点）
    # ------------------------------------------------------------------

    async def list_platforms(self) -> list[dict]:
        """GET /api/v1/platforms — 获取平台列表。"""
        try:
            stmt = select(PlatformRecord).order_by(PlatformRecord.id)
            rows = (await self._session.execute(stmt)).scalars().all()
            return [self._to_namespace(p) for p in rows]
        except Exception as exc:
            logger.error("list_platforms_failed", error=str(exc))
            return []

    async def get_platform(self, platform_id: int) -> dict:
        """GET /api/v1/platforms/{id} — 获取平台详情。"""
        platform = await self._get_platform_or_none(platform_id)
        if platform is None:
            return None
        return self._to_namespace(platform)

    async def create_platform(self, data: dict, user_id: int | None = None) -> Any:
        """POST /api/v1/platforms — 注册平台。

        流程：
        1. 校验 platform_type
        2. CredentialManager.encrypt_password()
        3. INSERT INTO platforms
        4. Audit log
        5. 返回结果（不含密码）
        """
        platform_type = data.get("platform_type", "")

        # 1. Validate platform_type
        try:
            PlatformType(platform_type)
        except ValueError:
            valid = [p.value for p in PlatformType]
            return {
                "success": False,
                "error": f"不支持的平台类型 '{platform_type}'，有效值: {valid}",
            }

        # 2. Encrypt password
        raw_password = data.get("password", "")
        password_encrypted = ""
        if raw_password:
            password_encrypted = await asyncio.to_thread(
                self._credential_manager.encrypt_password, raw_password
            )

        # 3. INSERT INTO platforms
        platform = PlatformRecord(
            name=data.get("name", ""),
            platform_type=platform_type,
            host=data.get("host", "localhost"),
            port=int(data.get("port", 0)),
            username=data.get("username", ""),
            password=password_encrypted,
            verify_ssl=bool(data.get("verify_ssl", False)),
            extra=data.get("extra", {}),
            connected=False,
        )
        self._session.add(platform)
        await self._session.commit()
        await self._session.refresh(platform)

        # 4. Audit log
        logger.info(
            "platform_created_v4",
            platform_id=platform.id,
            platform_name=platform.name,
            platform_type=platform_type,
            user_id=user_id,
        )

        # 5. Return without password
        return self._to_namespace(platform)

    async def update_platform(self: object, platform_id: int, data: dict, user_id: int | None = None) -> Any:
        """PUT /api/v1/platforms/{id} — 更新平台配置。

        若请求中包含新密码则重新加密；其余字段按 patch 语义更新。
        """
        platform = await self._get_platform_or_none(platform_id)
        if platform is None:
            return {"success": False, "error": f"平台 {platform_id} 不存在"}

        # If password changed -> re-encrypt
        if "password" in data and data["password"]:
            platform.password = await asyncio.to_thread(
                self._credential_manager.encrypt_password, data["password"]
            )

        # Patch 其它字段（排除 password，已单独处理）
        updatable_fields = ("name", "host", "port", "username", "verify_ssl", "extra")
        for field in updatable_fields:
            if field in data:
                setattr(platform, field, data[field])

        platform.updated_at = datetime.now(timezone.utc)
        await self._session.commit()
        await self._session.refresh(platform)

        logger.info(
            "platform_updated_v4",
            platform_id=platform_id,
            user_id=user_id,
        )

        return self._to_namespace(platform)

    async def delete_platform(self, platform_id: int) -> None:
        """DELETE /api/v1/platforms/{id} — 删除平台。"""
        platform = await self._get_platform_or_none(platform_id)
        if platform is None:
            logger.warning("platform_delete_not_found", platform_id=platform_id)
            return

        await self._session.delete(platform)
        await self._session.commit()

        logger.info("platform_deleted_v4", platform_id=platform_id)

    async def test_connection(self, platform_id: int) -> dict:
        """POST /api/v1/platforms/{id}/test — 测试连接。

        流程：
        1. 加载平台配置（解密密码）
        2. AdapterFactory.create(platform_type, config)
        3. adapter.test_connection()
        4. 更新 platforms.connected = result.success
        5. 返回 {success, version, latency_ms, detail}
        """
        try:
            adapter, platform = await self._load_platform_adapter(platform_id)
        except ValueError as exc:
            return {"success": False, "error": str(exc)}

        result: AdapterResult = await adapter.test_connection()

        # 4. Update connected status
        platform.connected = result.success
        platform.updated_at = datetime.now(timezone.utc)
        await self._session.commit()

        logger.info(
            "platform_test_connection_v4",
            platform_id=platform_id,
            success=result.success,
            duration_ms=result.duration_ms,
        )

        return {
            "success": result.success,
            "data": result.data if result.success else None,
            "error": result.error if not result.success else None,
            "version": result.data.get("version", "unknown") if result.success else None,
            "latency_ms": result.duration_ms,
        }

    async def sync_devices(self, platform_id: int) -> dict:
        """POST /api/v1/platforms/{id}/sync — 同步设备。

        流程：
        1. 加载平台配置
        2. AdapterFactory.create() + adapter.sync_devices()
        3. UPSERT INTO assets (按 name 去重)
        4. 更新 platforms.last_sync_at / vm_count / host_count
        5. 返回 {success, vms_synced, hosts_synced, datastores_synced, devices_synced, duration_ms, errors}
        """
        started = time.monotonic()
        errors: list[str] = []

        try:
            adapter, platform = await self._load_platform_adapter(platform_id)
        except ValueError as exc:
            return {"vms_synced": 0, "hosts_synced": 0, "datastores_synced": 0,
                    "duration_ms": 0, "errors": [str(exc)]}

        # Connect & sync
        result: AdapterResult = await adapter.sync_devices()
        if not result.success:
            error_msg = result.error or "sync_devices 返回失败"
            errors.append(error_msg)
            duration_ms = int((time.monotonic() - started) * 1000)
            logger.error(
                "platform_sync_failed_v4",
                platform_id=platform_id,
                error=error_msg,
            )
            return {"vms_synced": 0, "hosts_synced": 0, "datastores_synced": 0,
                    "duration_ms": duration_ms, "errors": errors}

        # Extract synced counts from adapter result
        devices: list[dict[str, Any]] = result.data.get("devices", [])
        vms_synced = sum(1 for d in devices if d.get("asset_type") == "vm")
        hosts_synced = sum(1 for d in devices if d.get("asset_type") == "host")
        datastores_synced = sum(1 for d in devices if d.get("asset_type") == "datastore")

        # 3. UPSERT INTO assets —— 用 platform + name 做去重键（Asset 表无 platform_id / external_id 字段）
        from app.models.asset import Asset, AssetStatus, AssetType

        for device in devices:
            try:
                device_name = device.get("name", "unknown-device")
                asset_type_raw = device.get("asset_type", "vm")

                # 映射 device_type 到 AssetType 枚举
                try:
                    asset_type_enum = AssetType(asset_type_raw)
                except ValueError:
                    asset_type_enum = AssetType.VM  # fallback

                # 按 (platform, name) 复合键去重
                platform_enum = self._platform_type_to_enum(platform.platform_type)
                stmt = select(Asset).where(
                    Asset.name == device_name,
                    Asset.platform == platform_enum,
                )
                existing = (await self._session.execute(stmt)).scalar_one_or_none()

                # Map status string to AssetStatus
                raw_status = device.get("status", "").lower()
                status_map = {
                    "running": AssetStatus.RUNNING,
                    "powered_on": AssetStatus.RUNNING,
                    "normal": AssetStatus.RUNNING,
                    "stopped": AssetStatus.STOPPED,
                    "powered_off": AssetStatus.STOPPED,
                    "error": AssetStatus.ERROR,
                }
                asset_status = status_map.get(raw_status, AssetStatus.RUNNING)

                if existing is None:
                    asset = Asset(
                        name=device_name,
                        asset_type=asset_type_enum,
                        platform=platform_enum,
                        status=asset_status,
                        ip_address=device.get("ip_address", ""),
                        hostname=device.get("hostname", ""),
                        tags={
                            "synced_from": platform.platform_type,
                            "source": "srev4_adapter",
                            "device_id": device.get("id", ""),
                        },
                        metadata_=device.get("metadata", {}),
                    )
                    self._session.add(asset)
                else:
                    existing.status = asset_status
                    existing.ip_address = device.get("ip_address", existing.ip_address)
                    existing.hostname = device.get("hostname", existing.hostname)
                    existing.metadata_ = device.get("metadata", existing.metadata_ or {})
                    existing.updated_at = datetime.now(timezone.utc)
            except Exception as exc:
                err_msg = f"资产导入失败 ({device.get('name', '?')}): {exc}"
                errors.append(err_msg)
                logger.warning("asset_upsert_failed_v4", device=device.get("name"), error=str(exc))

        await self._session.commit()

        # 4. Delete assets from this platform that no longer exist on the source
        synced_names = {(d.get("name", ""), d.get("asset_type", "vm")) for d in devices}
        platform_enum = self._platform_type_to_enum(platform.platform_type)
        existing_stmt = select(Asset).where(Asset.platform == platform_enum)
        existing_result = await self._session.execute(existing_stmt)
        existing_assets = list(existing_result.scalars().all())

        deleted_count = 0
        for asset in existing_assets:
            if (asset.name, asset.asset_type.value) not in synced_names:
                await self._session.delete(asset)
                deleted_count += 1

        if deleted_count > 0:
            await self._session.commit()
            logger.info("platform_sync_deleted_stale", platform_id=platform_id, deleted=deleted_count)

        # 5. Update platform sync metadata
        platform.last_sync_at = datetime.now(timezone.utc)
        platform.connected = True
        platform.vm_count = vms_synced
        platform.host_count = hosts_synced
        await self._session.commit()

        duration_ms = int((time.monotonic() - started) * 1000)

        logger.info(
            "platform_sync_success_v4",
            platform_id=platform_id,
            vms_synced=vms_synced,
            hosts_synced=hosts_synced,
            duration_ms=duration_ms,
        )

        return {
            "success": result.success,
            "vms_synced": vms_synced,
            "hosts_synced": hosts_synced,
            "datastores_synced": datastores_synced,
            "devices_synced": vms_synced + hosts_synced + datastores_synced,
            "duration_ms": duration_ms,
            "errors": errors,
        }

    async def sync_all_platforms(self) -> dict:
        """POST /api/v1/platforms/sync-all — 同步全部已连接平台。

        仅同步 connected=true 的平台。
        """
        stmt = select(PlatformRecord).where(PlatformRecord.connected == True)  # noqa: E712
        rows = (await self._session.execute(stmt)).scalars().all()

        results: list[dict[str, Any]] = []
        for platform in rows:
            sync_result = await self.sync_devices(platform.id)
            results.append({
                "platform_id": platform.id,
                "platform_name": platform.name,
                "result": sync_result,
            })

        total_vms = sum(r["result"].get("vms_synced", 0) for r in results)
        total_hosts = sum(r["result"].get("hosts_synced", 0) for r in results)
        all_errors = [err for r in results for err in r["result"].get("errors", [])]

        logger.info(
            "sync_all_platforms_v4",
            total_platforms=len(results),
            total_vms=total_vms,
            total_hosts=total_hosts,
        )

        return {
            "total_platforms": len(results),
            "total_vms_synced": total_vms,
            "total_hosts_synced": total_hosts,
            "sync_results": results,
            "errors": all_errors,
        }

    async def get_inventory_summary(self) -> dict:
        """GET /api/v1/platforms/inventory — 库存摘要。

        从所有平台的 assets 聚合统计（纯本地数据库查询）。
        """
        from app.models.asset import Asset, AssetType

        stmt = select(PlatformRecord)
        platforms = (await self._session.execute(stmt)).scalars().all()

        platform_summaries: list[dict[str, Any]] = []
        total_vms = 0
        total_hosts = 0
        total_datastores = 0

        for platform in platforms:
            # Query assets for this platform — map platform_type string to Platform enum
            asset_stmt = select(Asset).where(
                Asset.platform == self._platform_type_to_enum(platform.platform_type)
            )
            assets = (await self._session.execute(asset_stmt)).scalars().all()

            vms = sum(1 for a in assets if a.asset_type == AssetType.VM)
            hosts = sum(1 for a in assets if a.asset_type == AssetType.HOST)
            datastores = sum(1 for a in assets if a.asset_type == AssetType.STORAGE)

            total_vms += vms
            total_hosts += hosts
            total_datastores += datastores

            platform_summaries.append({
                "id": platform.id,
                "name": platform.name,
                "type": platform.platform_type,
                "host": platform.host,
                "port": platform.port,
                "connected": platform.connected,
                "last_sync_at": platform.last_sync_at.isoformat() if platform.last_sync_at else None,
                "vm_count": vms,
                "host_count": hosts,
                "datastore_count": datastores,
            })

        return {
            "platforms": platform_summaries,
            "total_platforms": len(platform_summaries),
            "total_vms": total_vms,
            "total_hosts": total_hosts,
            "total_datastores": total_datastores,
        }

    # ------------------------------------------------------------------
    # 内部方法
    # ------------------------------------------------------------------

    async def _load_platform_adapter(
        self,
        platform_id: int,
    ) -> tuple[Any, PlatformRecord]:
        """内部方法：加载平台配置 + 创建适配器。

        流程：
        1. SELECT * FROM platforms WHERE id=?
        2. CredentialManager.decrypt_password(password_encrypted)
        3. AdapterFactory.create(platform_type, config)

        Returns:
            (adapter_instance, platform_record)

        Raises:
            ValueError: 平台不存在
        """
        # 1. SELECT
        platform = await self._get_platform_or_none(platform_id)
        if platform is None:
            raise ValueError(f"平台 {platform_id} 不存在")

        # 2. Decrypt password
        password = ""
        if platform.password:
            password = await asyncio.to_thread(
                self._credential_manager.decrypt_password,
                platform.password,
            )

        # 3. Build config dict for adapter
        config: dict[str, Any] = {
            "host": platform.host,
            "port": platform.port,
            "username": platform.username,
            "password": password,
            "verify_ssl": platform.verify_ssl,
            **(platform.extra or {}),
        }

        try:
            ptype = PlatformType(platform.platform_type)
        except ValueError:
            raise ValueError(
                f"不支持的平台类型 '{platform.platform_type}'，"
                f"有效值: {[p.value for p in PlatformType]}"
            )

        adapter = get_adapter(ptype, config)
        return adapter, platform

    # ------------------------------------------------------------------
    # 私有工具
    # ------------------------------------------------------------------

    async def _get_platform_or_none(self, platform_id: int) -> PlatformRecord | None:
        """根据 ID 查询平台记录。"""
        stmt = select(PlatformRecord).where(PlatformRecord.id == platform_id)
        return (await self._session.execute(stmt)).scalar_one_or_none()

    @staticmethod
    def _platform_type_to_enum(platform_type: str) -> Platform:
        """Map a platform_type string (e.g. 'vsphere') to the Platform enum.

        The database stores lowercase platform_type strings, while the Python
        enum uses values like 'VSPHERE'. This helper performs case-insensitive
        lookup and falls back to Platform.OTHER.
        """
        lookup = {p.value.lower(): p for p in Platform}
        return lookup.get(platform_type.lower(), Platform.OTHER)

    @staticmethod
    def _to_namespace(platform: PlatformRecord) -> SimpleNamespace:
        """将 PlatformRecord 转为 API 安全的命名空间（不含密码）。"""
        return SimpleNamespace(
            id=platform.id, external_id=platform.external_id,
            name=platform.name, platform_type=platform.platform_type,
            host=platform.host, port=platform.port, username=platform.username,
            verify_ssl=platform.verify_ssl, connected=platform.connected,
            last_sync_at=platform.last_sync_at.isoformat() if platform.last_sync_at else None,
            created_at=platform.created_at.isoformat() if platform.created_at else None,
            updated_at=platform.updated_at.isoformat() if platform.updated_at else None,
            extra=platform.extra or {},
        )
