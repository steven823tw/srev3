"""VMware collector — collect data from vSphere via pyVmomi.

Pure Python implementation using pyVmomi.
"""
from __future__ import annotations

import asyncio
import time
from typing import Any

import structlog

from app.collectors.base import BaseCollector, CollectResult

logger = structlog.get_logger(__name__)


class VMwareCollector(BaseCollector):
    """Collect data from VMware vSphere via pyVmomi.

    Uses pyVmomi's SmartConnect for connection and ServiceInstance
    for data retrieval.  All blocking calls are wrapped in
    asyncio.to_thread() for async compatibility.
    """

    def __init__(
        self,
        host: str,
        username: str,
        password: str,
        port: int = 443,
        verify_ssl: bool = False,
        timeout_sec: int = 120,
    ) -> None:
        self._host = host
        self._username = username
        self._password = password
        self._port = port
        self._verify_ssl = verify_ssl
        self._timeout = timeout_sec
        self._si = None  # ServiceInstance (cached connection)

    async def collect(self, target: str, cmd: str, args: dict | None = None) -> CollectResult:
        """Execute a VMware data collection command.

        The 'cmd' field in CheckUnit YAML specifies what to collect:
        - "host.cpu" → collect host CPU stats
        - "host.memory" → collect host memory stats
        - "host.connection" → collect host connection state
        - "cluster.ha" → collect cluster HA config
        - "datastore.space" → collect datastore free space
        - "snapshot.list" → list VM snapshots
        - "cert.check" → check certificate expiry
        - "ntp.config" → check NTP configuration
        - "vsan.health" → check vSAN health

        Args:
            target: The target object name (host, cluster, datastore, etc.)
            cmd: The collection command identifier.
            args: Optional arguments (e.g., days for snapshot age).

        Returns:
            CollectResult with collected data or error.
        """
        start = time.monotonic()

        try:
            # Ensure connection (with timeout)
            if self._si is None:
                self._si = await asyncio.wait_for(
                    asyncio.to_thread(self._connect),
                    timeout=30,  # 30s connection timeout
                )

            # Route to appropriate collection method
            result_value = await asyncio.wait_for(
                self._dispatch(cmd, target, args),
                timeout=self._timeout,
            )

            duration_ms = int((time.monotonic() - start) * 1000)
            return CollectResult(
                success=True,
                raw_value=result_value,
                duration_ms=duration_ms,
            )

        except asyncio.TimeoutError:
            duration_ms = int((time.monotonic() - start) * 1000)
            return CollectResult(
                success=False,
                error=f"VMware collection timed out after {self._timeout}s",
                duration_ms=duration_ms,
            )
        except Exception as e:
            duration_ms = int((time.monotonic() - start) * 1000)
            logger.error("vmware_collect_error", cmd=cmd, target=target, error=str(e))
            return CollectResult(
                success=False,
                error=str(e),
                duration_ms=duration_ms,
            )

    def _connect(self):
        """Establish connection to vCenter (blocking)."""
        from pyVim.connect import SmartConnect
        import ssl

        context = None
        if not self._verify_ssl:
            context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
            context.check_hostname = False
            context.verify_mode = ssl.CERT_NONE

        return SmartConnect(
            host=self._host,
            user=self._username,
            pwd=self._password,
            port=self._port,
            sslContext=context,
        )

    async def _dispatch(self, cmd: str, target: str, args: dict | None) -> Any:
        """Dispatch collection command to appropriate method."""
        dispatch_map = {
            "host.cpu": self._collect_host_cpu,
            "host.memory": self._collect_host_memory,
            "host.connection": self._collect_host_connection,
            "cluster.ha": self._collect_cluster_ha,
            "cluster.drs": self._collect_cluster_drs,
            "datastore.space": self._collect_datastore_space,
            "snapshot.list": self._collect_snapshots,
            "cert.check": self._collect_cert,
            "ntp.config": self._collect_ntp,
            "vsan.health": self._collect_vsan_health,
        }

        method = dispatch_map.get(cmd)
        if method is None:
            raise ValueError(f"Unknown VMware collection command: {cmd}")

        return await asyncio.to_thread(method, target, args)

    def _collect_host_cpu(self, target: str, args: dict | None) -> float:
        """Collect host CPU usage average."""
        from pyVmomi import vim
        content = self._si.RetrieveContent()
        host = self._find_object(content, vim.HostSystem, target)
        if host is None:
            raise ValueError(f"Host not found: {target}")
        return round(host.summary.quickStats.overallCpuUsage / host.summary.hardware.cpuMhz * 100, 2)

    def _collect_host_memory(self, target: str, args: dict | None) -> float:
        """Collect host memory usage percentage."""
        from pyVmomi import vim
        content = self._si.RetrieveContent()
        host = self._find_object(content, vim.HostSystem, target)
        if host is None:
            raise ValueError(f"Host not found: {target}")
        total_mb = host.summary.hardware.memorySize // (1024 * 1024)
        usage_mb = host.summary.quickStats.overallMemoryUsage
        return round(usage_mb / total_mb * 100, 2) if total_mb > 0 else 0.0

    def _collect_host_connection(self, target: str, args: dict | None) -> str:
        """Collect host connection state."""
        from pyVmomi import vim
        content = self._si.RetrieveContent()
        host = self._find_object(content, vim.HostSystem, target)
        if host is None:
            raise ValueError(f"Host not found: {target}")
        return host.summary.runtime.connectionState

    def _collect_cluster_ha(self, target: str, args: dict | None) -> str:
        """Collect cluster HA enabled status."""
        from pyVmomi import vim
        content = self._si.RetrieveContent()
        cluster = self._find_object(content, vim.ClusterComputeResource, target)
        if cluster is None:
            raise ValueError(f"Cluster not found: {target}")
        return str(cluster.configurationEx.dasConfig.enabled)

    def _collect_cluster_drs(self, target: str, args: dict | None) -> str:
        """Collect cluster DRS enabled status."""
        from pyVmomi import vim
        content = self._si.RetrieveContent()
        cluster = self._find_object(content, vim.ClusterComputeResource, target)
        if cluster is None:
            raise ValueError(f"Cluster not found: {target}")
        return str(cluster.configurationEx.drsConfig.enabled)

    def _collect_datastore_space(self, target: str, args: dict | None) -> float:
        """Collect datastore free space in GB."""
        from pyVmomi import vim
        content = self._si.RetrieveContent()
        ds = self._find_object(content, vim.Datastore, target)
        if ds is None:
            raise ValueError(f"Datastore not found: {target}")
        return round(ds.summary.freeSpace / (1024 ** 3), 2)

    def _collect_snapshots(self, target: str, args: dict | None) -> list[dict]:
        """Collect all snapshots across VMs."""
        from pyVmomi import vim
        from datetime import datetime, timezone, timedelta

        content = self._si.RetrieveContent()
        container = content.viewManager.CreateContainerView(
            content.rootFolder, [vim.VirtualMachine], True
        )

        days = (args or {}).get("days", 60)
        cutoff = datetime.now(timezone.utc) - timedelta(days=days)
        snapshots = []

        for vm in container.view:
            if vm.snapshot is None:
                continue
            self._walk_snapshots(vm, vm.snapshot.rootSnapshotList, snapshots, cutoff, days)

        container.Destroy()
        return snapshots

    def _walk_snapshots(self, vm, snap_list, result, cutoff, days):
        """Recursively walk snapshot tree."""
        from datetime import datetime, timezone
        for snap in snap_list:
            age_days = (datetime.now(timezone.utc) - snap.createTime.replace(tzinfo=timezone.utc)).days
            if snap.createTime < cutoff:
                result.append({
                    "VM": vm.name,
                    "Name": snap.name,
                    "Created": snap.createTime.isoformat(),
                    "AgeDays": age_days,
                })
            if hasattr(snap, "childSnapshotList") and snap.childSnapshotList:
                self._walk_snapshots(vm, snap.childSnapshotList, result, cutoff, days)

    def _collect_cert(self, target: str, args: dict | None) -> int:
        """Collect days until certificate expiry."""
        from pyVmomi import vim
        from datetime import datetime, timezone

        content = self._si.RetrieveContent()
        host = self._find_object(content, vim.HostSystem, target)
        if host is None:
            raise ValueError(f"Host not found: {target}")

        cert_manager = content.certificateManager
        try:
            certs = cert_manager.getCertificateInfo(entity=host)
            if certs and hasattr(certs, "notAfter"):
                days_left = (certs.notAfter.replace(tzinfo=timezone.utc) - datetime.now(timezone.utc)).days
                return days_left
        except Exception:
            pass
        return -1

    def _collect_ntp(self, target: str, args: dict | None) -> str:
        """Collect NTP server configuration."""
        from pyVmomi import vim
        content = self._si.RetrieveContent()
        host = self._find_object(content, vim.HostSystem, target)
        if host is None:
            raise ValueError(f"Host not found: {target}")

        ntp_config = host.config.dateTimeInfo.ntpConfig
        if ntp_config and ntp_config.server:
            return ";".join(ntp_config.server)
        return "NONE"

    def _collect_vsan_health(self, target: str, args: dict | None) -> int:
        """Collect vSAN unhealthy object count.

        TODO(v3.4): Implement using vSAN Management SDK (vsanapi).
        Current placeholder returns 0 (always pass) — vSAN health
        checks will not detect real issues until implemented.
        """
        logger.warning(
            "vsan_health_placeholder",
            target=target,
            message="vSAN health check uses placeholder implementation — always returns 0",
        )
        return 0

    def _find_object(self, content, vim_type, name):
        """Find a managed object by name."""
        container = content.viewManager.CreateContainerView(
            content.rootFolder, [vim_type], True
        )
        for obj in container.view:
            if obj.name == name:
                container.Destroy()
                return obj
        container.Destroy()
        return None

    def disconnect(self):
        """Disconnect from vCenter."""
        if self._si:
            try:
                from pyVim.connect import Disconnect
                Disconnect(self._si)
            except Exception:
                pass
            self._si = None
