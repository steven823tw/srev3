"""Adapter collector — collect data via platform adapters (FC, vSphere, KVM).

Uses the existing platform adapters configured in the database,
so no additional credentials are needed.
"""
from __future__ import annotations

import asyncio
import time
from typing import Any

import structlog

from app.collectors.base import BaseCollector, CollectResult

logger = structlog.get_logger(__name__)


class AdapterCollector(BaseCollector):
    """Collect data from infrastructure platforms via adapters.

    Reads platform credentials from the database and uses the
    FusionCompute or vSphere adapter to collect real-time metrics.
    """

    def __init__(self, **kwargs: Any) -> None:
        pass  # No constructor args needed — we load from DB

    async def collect(self, target: str, cmd: str, args: dict | None = None) -> CollectResult:
        """Execute a collection command via the platform adapter.

        cmd format: "platform_type:metric_type"
        Examples:
          - "fusioncompute:vm_cpu" → collect CPU from FC VM named 'target'
          - "vsphere:vm_memory" → collect memory from vSphere VM named 'target'
          - "fusioncompute:host_cpu" → collect CPU from FC host named 'target'
        """
        start = time.monotonic()

        try:
            parts = cmd.split(":")
            if len(parts) != 2:
                return CollectResult(success=False, error=f"Invalid cmd format: {cmd}. Expected 'platform:metric'")

            platform_type, metric_type = parts

            # Get platform adapter
            adapter, platform = await self._get_adapter(platform_type)
            if adapter is None:
                return CollectResult(success=False, error=f"Platform '{platform_type}' not found or not connected")

            # Collect data based on metric type
            raw_value = await self._collect_metric(adapter, platform_type, metric_type, target)

            duration_ms = int((time.monotonic() - start) * 1000)
            return CollectResult(success=True, raw_value=raw_value, duration_ms=duration_ms)

        except Exception as e:
            duration_ms = int((time.monotonic() - start) * 1000)
            logger.error("adapter_collector_error", target=target, cmd=cmd, error=str(e))
            return CollectResult(success=False, error=str(e), duration_ms=duration_ms)

    async def _get_adapter(self, platform_type: str):
        """Get platform adapter from database."""
        from app.core.database import _get_session_factory
        from app.models.platform import PlatformRecord
        from app.platforms.factory import get_adapter
        from app.platforms import PlatformType
        from app.core.credentials import get_credential_manager
        from sqlalchemy import select

        factory = _get_session_factory()
        async with factory() as session:
            stmt = select(PlatformRecord).where(
                PlatformRecord.platform_type == platform_type,
                PlatformRecord.connected.is_(True),
            )
            result = await session.execute(stmt)
            platform = result.scalar_one_or_none()

            if platform is None:
                return None, None

            # Decrypt password
            cm = get_credential_manager()
            password = ""
            if platform.password:
                try:
                    password = cm.decrypt_password(platform.password)
                except Exception:
                    return None, None

            config = {
                "host": platform.host,
                "port": platform.port,
                "username": platform.username,
                "password": password,
                "verify_ssl": platform.verify_ssl,
            }

            try:
                ptype = PlatformType(platform_type)
                adapter = get_adapter(ptype, config)
                return adapter, platform
            except Exception:
                return None, None

    async def _collect_metric(self, adapter, platform_type: str, metric_type: str, target: str) -> Any:
        """Collect a specific metric from the adapter."""
        from app.platforms import PlatformType

        if platform_type == "fusioncompute":
            return await self._collect_fc(adapter, metric_type, target)
        elif platform_type == "vsphere":
            return await self._collect_vsphere(adapter, metric_type, target)
        else:
            return await self._collect_generic(adapter, metric_type, target)

    async def _collect_fc(self, adapter, metric_type: str, target: str) -> Any:
        """Collect metrics from FusionCompute."""
        site_id = await adapter._get_site_id()

        if metric_type == "vm_cpu" or metric_type == "vm_memory" or metric_type == "vm_disk":
            # Get VM list and find by name
            vms_data = await adapter._request("GET", f"/service/sites/{site_id}/vms")
            for vm in vms_data.get("vms", []):
                if vm.get("name") == target:
                    # Get detailed VM info
                    detail = await adapter._request("GET", vm.get("uri", ""))
                    cfg = detail.get("vmConfig", {})
                    cpu = cfg.get("cpu", {})
                    mem = cfg.get("memory", {})
                    disks = cfg.get("disks", [])

                    if metric_type == "vm_cpu":
                        return {"cores": cpu.get("quantity", 0), "usage_pct": 0}
                    elif metric_type == "vm_memory":
                        return {"total_mb": mem.get("quantityMB", 0), "usage_pct": 0}
                    elif metric_type == "vm_disk":
                        total_gb = sum(d.get("quantityGB", 0) for d in disks)
                        return {"total_gb": total_gb, "disk_count": len(disks)}
            return {"error": f"VM '{target}' not found"}

        elif metric_type == "vm_status":
            vms_data = await adapter._request("GET", f"/service/sites/{site_id}/vms")
            for vm in vms_data.get("vms", []):
                if vm.get("name") == target:
                    return {"status": vm.get("status", "unknown")}
            return {"error": f"VM '{target}' not found"}

        elif metric_type == "host_cpu" or metric_type == "host_memory":
            hosts_data = await adapter._request("GET", f"/service/sites/{site_id}/hosts")
            for host in hosts_data.get("hosts", []):
                if host.get("name") == target:
                    if metric_type == "host_cpu":
                        return {
                            "cores": host.get("cpuQuantity", 0),
                            "usage_pct": host.get("cpuUsage", 0),
                        }
                    else:
                        return {
                            "total_mb": host.get("memQuantityMB", 0),
                            "usage_pct": host.get("memUsage", 0),
                        }
            return {"error": f"Host '{target}' not found"}

        elif metric_type == "ds_usage":
            ds_data = await adapter._request("GET", f"/service/sites/{site_id}/datastores/ex")
            for ds in ds_data.get("datastores", []):
                if ds.get("name") == target:
                    cap = ds.get("capacityGB", 0)
                    used = ds.get("usedSizeGB", 0)
                    return {
                        "capacity_gb": cap,
                        "used_gb": used,
                        "usage_pct": round(used / cap * 100, 1) if cap > 0 else 0,
                    }
            return {"error": f"Datastore '{target}' not found"}

        return {"error": f"Unknown FC metric: {metric_type}"}

    async def _collect_vsphere(self, adapter, metric_type: str, target: str) -> Any:
        """Collect metrics from vSphere via pyVmomi."""
        from pyVmomi import vim

        si = await adapter._get_si()

        if metric_type in ("vm_cpu", "vm_memory", "vm_disk", "vm_status", "vm_snapshot"):
            # Find VM by name
            container = si.content.viewManager.CreateContainerView(
                si.content.rootFolder, [vim.VirtualMachine], True
            )
            for vm in container.view:
                if vm.name == target:
                    if metric_type == "vm_cpu":
                        qs = vm.summary.quickStats
                        return {
                            "cores": vm.config.hardware.numCPU if vm.config else 0,
                            "usage_mhz": qs.overallCpuUsage if qs else 0,
                        }
                    elif metric_type == "vm_memory":
                        qs = vm.summary.quickStats
                        total_mb = vm.config.hardware.memoryMB if vm.config else 0
                        used_mb = qs.guestMemoryUsage if qs else 0
                        return {
                            "total_mb": total_mb,
                            "used_mb": used_mb,
                            "usage_pct": round(used_mb / total_mb * 100, 1) if total_mb > 0 else 0,
                        }
                    elif metric_type == "vm_disk":
                        disk_count = sum(1 for d in vm.config.hardware.device if isinstance(d, vim.vm.device.VirtualDisk)) if vm.config else 0
                        committed = vm.summary.storage.committed if vm.summary.storage else 0
                        return {"disk_count": disk_count, "committed_gb": round(committed / (1024**3), 1)}
                    elif metric_type == "vm_status":
                        return {"status": "running" if vm.runtime.powerState == vim.VirtualMachinePowerState.poweredOn else "stopped"}
                    elif metric_type == "vm_snapshot":
                        snap_count = 0
                        if vm.snapshot and vm.snapshot.rootSnapshotList:
                            snap_count = len(vm.snapshot.rootSnapshotList)
                        return {"snapshot_count": snap_count}
            return {"error": f"VM '{target}' not found"}

        elif metric_type in ("host_cpu", "host_memory"):
            container = si.content.viewManager.CreateContainerView(
                si.content.rootFolder, [vim.HostSystem], True
            )
            for host in container.view:
                if host.name == target:
                    qs = host.summary.quickStats
                    if metric_type == "host_cpu":
                        return {
                            "cores": host.hardware.cpuInfo.numCpuCores if host.hardware else 0,
                            "usage_mhz": qs.overallCpuUsage if qs else 0,
                        }
                    else:
                        total_mb = host.hardware.memorySize // (1024 * 1024) if host.hardware else 0
                        return {
                            "total_mb": total_mb,
                            "used_mb": qs.overallMemoryUsage if qs else 0,
                            "usage_pct": round(qs.overallMemoryUsage / total_mb * 100, 1) if total_mb > 0 and qs else 0,
                        }
            return {"error": f"Host '{target}' not found"}

        elif metric_type == "ds_usage":
            container = si.content.viewManager.CreateContainerView(
                si.content.rootFolder, [vim.Datastore], True
            )
            for ds in container.view:
                if ds.name == target:
                    cap = ds.summary.capacity // (1024**3) if ds.summary else 0
                    free = ds.summary.freeSpace // (1024**3) if ds.summary else 0
                    used = cap - free
                    return {
                        "capacity_gb": cap,
                        "used_gb": used,
                        "usage_pct": round(used / cap * 100, 1) if cap > 0 else 0,
                    }
            return {"error": f"Datastore '{target}' not found"}

        return {"error": f"Unknown vSphere metric: {metric_type}"}

    async def _collect_generic(self, adapter, metric_type: str, target: str) -> Any:
        """Generic collection via adapter."""
        return {"error": f"Unsupported platform for metric: {metric_type}"}
