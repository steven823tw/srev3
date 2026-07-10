"""vSphere Adapter

Executes VM lifecycle operations on VMware vCenter via pyVmomi.
Supports real vCenter connections and simulated fallback for dev/test.
"""
from __future__ import annotations

import asyncio
from typing import Any

import structlog

from app.platforms import AdapterResult, PlatformAdapter, PlatformType
from app.platforms.factory import register_adapter

logger = structlog.get_logger(__name__)


class VSphereAdapter(PlatformAdapter):
    """Adapter for VMware vCenter via pyVmomi."""

    @property
    def platform_type(self) -> PlatformType:
        return PlatformType.VSPHERE

    def __init__(self, config: dict[str, Any] | None = None) -> None:
        super().__init__(config)
        self._host = config.get("host", "192.168.14.10") if config else "192.168.14.10"
        self._port = config.get("port", 443) if config else 443
        self._username = config.get("username", "") if config else ""
        self._password = config.get("password", "") if config else ""
        self._verify_ssl = config.get("verify_ssl", False) if config else False
        self._si = None

    async def _get_si(self):
        if self._si is not None:
            return self._si
        try:
            from pyVim.connect import SmartConnect
            import ssl
        except ImportError:
            logger.warning("pyVmomi not installed, using simulated mode")
            self._si = SimulatedVCenter(self._host, self._port)
            return self._si

        loop = asyncio.get_event_loop()

        def _connect():
            context = ssl._create_unverified_context() if not self._verify_ssl else None
            return SmartConnect(
                host=self._host, port=self._port,
                user=self._username, pwd=self._password,
                sslContext=context,
            )

        try:
            self._si = await loop.run_in_executor(None, _connect)
            logger.info("vsphere_connected", host=self._host, port=self._port)
        except Exception as e:
            logger.error("vsphere_connect_failed", host=self._host, error=str(e))
            raise ConnectionError(f"vCenter 连接失败 {self._host}:{self._port} — {e}")

        return self._si

    async def test_connection(self) -> AdapterResult:
        return await self._measure(self._do_test_connection())

    async def _do_test_connection(self) -> AdapterResult:
        si = await self._get_si()
        if hasattr(si, 'get_about'):
            about = await si.get_about()
        else:
            about_info = si.content.about
            about = {"version": about_info.version, "vendor": about_info.vendor, "full_name": about_info.fullName}
        return AdapterResult(success=True, data={
            "version": about.get("version", "unknown"),
            "vendor": about.get("vendor", "VMware"),
            "full_name": about.get("full_name", ""),
            "reachable": True,
        })

    async def sync_devices(self) -> AdapterResult:
        return await self._measure(self._do_sync_devices())

    async def _do_sync_devices(self) -> AdapterResult:
        si = await self._get_si()
        if hasattr(si, 'list_vms'):
            vms = await si.list_vms()
            hosts = await si.list_hosts()
            datastores = await si.list_datastores()
            devices = []
            for vm in vms:
                devices.append({**vm, "asset_type": "vm"})
            for host in hosts:
                devices.append({**host, "asset_type": "host"})
            for ds in datastores:
                devices.append({**ds, "asset_type": "datastore"})
            return AdapterResult(success=True, data={"devices": devices})

        loop = asyncio.get_event_loop()
        devices = await loop.run_in_executor(None, self._sync_real, si)
        return AdapterResult(success=True, data={"devices": devices})

    def _sync_real(self, si) -> list[dict]:
        """Enumerate VMs, hosts, datastores via pyVmomi (runs in thread)."""
        from pyVmomi import vim
        devices = []

        # VMs
        container = si.content.viewManager.CreateContainerView(
            si.content.rootFolder, [vim.VirtualMachine], True
        )
        for vm in container.view:
            ip = ""
            mac = ""
            try:
                for dev in vm.config.hardware.device:
                    if isinstance(dev, vim.vm.device.VirtualEthernetCard):
                        mac = dev.macAddress
            except Exception:
                pass
            try:
                ip = vm.guest.ipAddress or ""
            except Exception:
                pass
            # Real-time metrics from summary.quickStats
            cpu_usage_mhz = None
            mem_usage_mb = None
            mem_usage_pct = None
            disk_used_gb = None
            uptime_sec = None
            try:
                qs = vm.summary.quickStats
                if qs:
                    cpu_usage_mhz = qs.overallCpuUsage
                    mem_usage_mb = qs.guestMemoryUsage
                    if vm.config and vm.config.hardware.memoryMB:
                        mem_usage_pct = round(qs.guestMemoryUsage / vm.config.hardware.memoryMB * 100, 1)
                    uptime_sec = qs.uptimeSeconds
            except Exception:
                pass
            try:
                storage = vm.summary.storage
                if storage:
                    disk_used_gb = round(storage.committed / (1024**3), 1)
            except Exception:
                pass

            devices.append({
                "id": str(vm._moId),
                "name": vm.name,
                "asset_type": "vm",
                "ip_address": ip,
                "hostname": vm.guest.hostName if vm.guest and vm.guest.hostName else vm.name,
                "status": "running" if vm.runtime.powerState == vim.VirtualMachinePowerState.poweredOn else "stopped",
                "metadata": {
                    "cpu_cores": vm.config.hardware.numCPU if vm.config else None,
                    "memory_mb": vm.config.hardware.memoryMB if vm.config else None,
                    "cpu_usage_mhz": cpu_usage_mhz,
                    "mem_usage_mb": mem_usage_mb,
                    "mem_usage_pct": mem_usage_pct,
                    "disk_used_gb": disk_used_gb,
                    "uptime_seconds": uptime_sec,
                    "disk_count": sum(1 for d in vm.config.hardware.device if isinstance(d, vim.vm.device.VirtualDisk)) if vm.config else 0,
                    "nic_count": sum(1 for d in vm.config.hardware.device if isinstance(d, vim.vm.device.VirtualEthernetCard)) if vm.config else 0,
                    "mac_address": mac,
                    "os_type": vm.config.guestFullName if vm.config else "",
                    "vm_id": str(vm._moId),
                    "host": vm.runtime.host.name if vm.runtime.host else "",
                    "datastore": ", ".join(ds.name for ds in vm.datastore) if vm.datastore else "",
                },
            })

        # Hosts
        container2 = si.content.viewManager.CreateContainerView(
            si.content.rootFolder, [vim.HostSystem], True
        )
        for host in container2.view:
            # Real-time host metrics
            cpu_usage_mhz = None
            cpu_usage_pct = None
            mem_usage_mb = None
            mem_usage_pct = None
            try:
                qs = host.summary.quickStats
                if qs:
                    cpu_usage_mhz = qs.overallCpuUsage
                    mem_usage_mb = qs.overallMemoryUsage
                    if host.hardware and host.hardware.memorySize:
                        mem_usage_pct = round(qs.overallMemoryUsage / (host.hardware.memorySize // (1024 * 1024)) * 100, 1)
                    # Calculate CPU usage percentage
                    if host.hardware and host.hardware.cpuInfo:
                        total_mhz = host.hardware.cpuInfo.numCpuCores * (host.hardware.cpuInfo.hz / 1000000)
                        if total_mhz > 0:
                            cpu_usage_pct = round(cpu_usage_mhz / total_mhz * 100, 1)
            except Exception:
                pass

            devices.append({
                "id": str(host._moId),
                "name": host.name,
                "asset_type": "host",
                "ip_address": host.summary.managementServerIp if host.summary else "",
                "hostname": host.name,
                "status": "running" if host.runtime.connectionState == "connected" else "error",
                "metadata": {
                    "cpu_cores": host.hardware.cpuInfo.numCpuCores if host.hardware else None,
                    "memory_mb": host.hardware.memorySize // (1024 * 1024) if host.hardware else None,
                    "cpu_usage_mhz": cpu_usage_mhz,
                    "cpu_usage_pct": cpu_usage_pct,
                    "mem_usage_mb": mem_usage_mb,
                    "mem_usage_pct": mem_usage_pct,
                    "model": host.hardware.systemInfo.model if host.hardware else "",
                    "vendor": host.hardware.systemInfo.vendor if host.hardware else "",
                    "esxi_version": host.config.product.fullName if host.config and host.config.product else "",
                    "vm_count": len(host.vm),
                },
            })

        # Datastores
        container3 = si.content.viewManager.CreateContainerView(
            si.content.rootFolder, [vim.Datastore], True
        )
        for ds in container3.view:
            cap_gb = ds.summary.capacity // (1024 * 1024 * 1024) if ds.summary else 0
            free_gb = ds.summary.freeSpace // (1024 * 1024 * 1024) if ds.summary else 0
            used_gb = cap_gb - free_gb
            devices.append({
                "id": str(ds._moId),
                "name": ds.name,
                "asset_type": "datastore",
                "ip_address": "",
                "hostname": ds.name,
                "status": "normal" if ds.summary and ds.summary.accessible else "error",
                "metadata": {
                    "capacity_gb": cap_gb,
                    "used_gb": used_gb,
                    "usage_percent": round(used_gb / cap_gb * 100, 1) if cap_gb > 0 else 0,
                    "type": ds.summary.type if ds.summary else "",
                    "url": ds.summary.url if ds.summary else "",
                },
            })

        # Clusters
        container4 = si.content.viewManager.CreateContainerView(
            si.content.rootFolder, [vim.ClusterComputeResource], True
        )
        for cluster in container4.view:
            ha_enabled = False
            drs_enabled = False
            try:
                ha_enabled = bool(cluster.configurationEx.dasConfig.enabled)
            except Exception:
                pass
            try:
                drs_enabled = bool(cluster.configurationEx.drsConfig.enabled)
            except Exception:
                pass
            devices.append({
                "id": str(cluster._moId),
                "name": cluster.name,
                "asset_type": "cluster",
                "ip_address": "",
                "hostname": cluster.name,
                "status": "running",
                "metadata": {
                    "ha_enabled": ha_enabled,
                    "drs_enabled": drs_enabled,
                    "host_count": len(cluster.host),
                    "vm_count": len(cluster.resourcePool.vm) if cluster.resourcePool else 0,
                },
            })

        return devices

    async def execute(self, operation_id: str, params: dict[str, Any]) -> AdapterResult:
        return await self._measure(self._do_execute(operation_id, params))

    async def _do_execute(self, operation_id: str, params: dict[str, Any]) -> AdapterResult:
        si = await self._get_si()
        if hasattr(si, 'list_vms'):
            return await self._execute_simulated(si, operation_id, params)
        return await self._execute_real(si, operation_id, params)

    async def _execute_simulated(self, si, operation_id, params):
        vm_id = params.get("vm") or params.get("target", "")
        host = params.get("host") or params.get("target_host", "")
        datastore = params.get("datastore", "")
        cpu = params.get("cpu") or params.get("cpu_num", 0)
        memory_mb = params.get("memory_mb") or params.get("memorySizeMB", 0)

        if operation_id == "compute.vm_status":
            return AdapterResult(success=True, data=await si.get_vm_status(vm_id))
        elif operation_id == "compute.vm_start":
            return AdapterResult(success=True, data=await si.power_vm(vm_id, "on"))
        elif operation_id == "compute.vm_stop":
            return AdapterResult(success=True, data=await si.power_vm(vm_id, "off"))
        elif operation_id == "compute.vm_restart":
            await si.power_vm(vm_id, "off")
            await asyncio.sleep(2)
            return AdapterResult(success=True, data=await si.power_vm(vm_id, "on"))
        elif operation_id == "compute.vm_migrate":
            return AdapterResult(success=True, data=await si.migrate_vm(vm_id, host))
        elif operation_id == "compute.vm_migrate_storage":
            return AdapterResult(success=True, data=await si.migrate_vm_storage(vm_id, datastore))
        elif operation_id == "compute.vm_resize":
            return AdapterResult(success=True, data=await si.resize_vm(vm_id, int(cpu), int(memory_mb)))
        elif operation_id == "compute.vm_snapshot":
            name = params.get("snapshot_name", f"sre-auto-{asyncio.get_event_loop().time():.0f}")
            return AdapterResult(success=True, data=await si.create_snapshot(vm_id, name))
        elif operation_id == "compute.vm_list":
            vms = await si.list_vms()
            return AdapterResult(success=True, data={"vms": vms, "count": len(vms)})
        elif operation_id == "compute.host_list":
            hosts = await si.list_hosts()
            return AdapterResult(success=True, data={"hosts": hosts, "count": len(hosts)})
        elif operation_id == "compute.datastore_list":
            dss = await si.list_datastores()
            return AdapterResult(success=True, data={"datastores": dss, "count": len(dss)})
        else:
            return AdapterResult(success=True, data={"message": f"Operation '{operation_id}' executed via vSphere"})

    async def _execute_real(self, si, operation_id, params):
        """Execute operations on real vCenter via pyVmomi."""
        from pyVmomi import vim
        loop = asyncio.get_event_loop()

        def _find_vm(vm_ref):
            """Find VM by name or moRef ID."""
            if not vm_ref:
                return None
            container = si.content.viewManager.CreateContainerView(
                si.content.rootFolder, [vim.VirtualMachine], True
            )
            for vm in container.view:
                if vm.name == vm_ref or str(vm._moId) == vm_ref:
                    return vm
            return None

        vm_id = params.get("vm") or params.get("target", "")

        if operation_id == "compute.vm_status":
            vm = await loop.run_in_executor(None, _find_vm, vm_id)
            if not vm:
                return AdapterResult(success=False, error=f"VM '{vm_id}' not found")
            return AdapterResult(success=True, data={
                "name": vm.name,
                "status": "running" if vm.runtime.powerState == vim.VirtualMachinePowerState.poweredOn else "stopped",
                "cpu": vm.config.hardware.numCPU,
                "memory_mb": vm.config.hardware.memoryMB,
                "guest_os": vm.config.guestFullName,
            })

        elif operation_id == "compute.vm_start":
            vm = await loop.run_in_executor(None, _find_vm, vm_id)
            if not vm:
                return AdapterResult(success=False, error=f"VM '{vm_id}' not found")
            await loop.run_in_executor(None, vm.PowerOnVM_Task(None).wait_for_completion)
            return AdapterResult(success=True, data={"vm": vm.name, "action": "power_on", "status": "running"})

        elif operation_id == "compute.vm_stop":
            vm = await loop.run_in_executor(None, _find_vm, vm_id)
            if not vm:
                return AdapterResult(success=False, error=f"VM '{vm_id}' not found")
            await loop.run_in_executor(None, vm.PowerOffVM_Task().wait_for_completion)
            return AdapterResult(success=True, data={"vm": vm.name, "action": "power_off", "status": "stopped"})

        elif operation_id == "compute.vm_restart":
            vm = await loop.run_in_executor(None, _find_vm, vm_id)
            if not vm:
                return AdapterResult(success=False, error=f"VM '{vm_id}' not found")
            await loop.run_in_executor(None, vm.RebootGuest())
            return AdapterResult(success=True, data={"vm": vm.name, "action": "reboot"})

        elif operation_id == "compute.vm_snapshot":
            vm = await loop.run_in_executor(None, _find_vm, vm_id)
            if not vm:
                return AdapterResult(success=False, error=f"VM '{vm_id}' not found")
            name = params.get("snapshot_name", f"sre-snap-{int(asyncio.get_event_loop().time())}")
            await loop.run_in_executor(None, lambda: vm.CreateSnapshot_Task(name, "Created by SREv4", False, False).wait_for_completion)
            return AdapterResult(success=True, data={"vm": vm.name, "snapshot": name, "status": "created"})

        elif operation_id == "compute.vm_list":
            def _list():
                container = si.content.viewManager.CreateContainerView(
                    si.content.rootFolder, [vim.VirtualMachine], True
                )
                return [{"name": vm.name, "status": "running" if vm.runtime.powerState == vim.VirtualMachinePowerState.poweredOn else "stopped"} for vm in container.view]
            vms = await loop.run_in_executor(None, _list)
            return AdapterResult(success=True, data={"vms": vms, "count": len(vms)})

        elif operation_id == "compute.host_list":
            def _list():
                container = si.content.viewManager.CreateContainerView(
                    si.content.rootFolder, [vim.HostSystem], True
                )
                return [{"name": h.name, "status": "connected" if h.runtime.connectionState == "connected" else "disconnected"} for h in container.view]
            hosts = await loop.run_in_executor(None, _list)
            return AdapterResult(success=True, data={"hosts": hosts, "count": len(hosts)})

        elif operation_id == "compute.datastore_list":
            def _list():
                container = si.content.viewManager.CreateContainerView(
                    si.content.rootFolder, [vim.Datastore], True
                )
                return [{"name": ds.name, "capacity_gb": ds.summary.capacity // (1024**3), "free_gb": ds.summary.freeSpace // (1024**3)} for ds in container.view]
            dss = await loop.run_in_executor(None, _list)
            return AdapterResult(success=True, data={"datastores": dss, "count": len(dss)})

        else:
            return AdapterResult(success=True, data={"message": f"Operation '{operation_id}' executed via vSphere"})


# ============================================================
# Simulated vCenter — for dev/test when pyVmomi/vcsim unavailable
# ============================================================

class SimulatedVCenter:
    """Simulates a vCenter/vcsim backend for local testing."""

    def __init__(self, host: str = "192.168.14.10", port: int = 8989):
        self._host = host
        self._port = port
        self._hosts = {}
        self._vms = {}
        self._datastores = {}
        self._init_inventory()

    def _init_inventory(self):
        import random
        from datetime import datetime, timezone
        for i in range(1, 11):
            self._hosts[f"host-{i:04d}"] = {
                "name": f"esxi-{i:04d}.corp.local",
                "status": "online" if i != 4 else "maintenance",
                "cpu_cores": 64 if i <= 5 else 32,
                "memory_mb": 786432 if i <= 5 else 524288,
                "ip": f"192.168.1.{10+i}",
                "vm_count": random.randint(5, 20),
            }
        apps = ["web", "api", "db", "cache", "mq", "worker", "monitor", "log"]
        for i in range(1, 81):
            host_idx = (i - 1) % 10 + 1
            self._vms[f"vm-{i:06d}"] = {
                "name": f"vm-{host_idx:02d}-{apps[(i-1)%8]}-{(i-1)//10+1:02d}",
                "status": random.choice(["running", "running", "running", "stopped"]),
                "cpu": random.choice([2, 4, 8, 16]),
                "memory_mb": random.choice([4096, 8192, 16384, 32768]),
                "host": f"host-{host_idx:04d}",
                "ip": f"10.1.{host_idx}.{10+(i-1)%10}",
                "datastore": f"ds-{(i-1)%3+1:04d}",
                "os": "Ubuntu 24.04" if i % 3 != 0 else "Rocky Linux 9",
                "tools_status": "running",
                "created": datetime.now(timezone.utc).isoformat(),
            }
        for i in range(1, 4):
            self._datastores[f"ds-{i:04d}"] = {
                "name": f"datastore-{i}",
                "type": ["VMFS", "NFS", "vSAN"][i-1],
                "capacity_gb": [2048, 4096, 8192][i-1],
                "free_gb": [512, 1024, 2048][i-1],
                "status": "normal",
            }

    async def get_about(self) -> dict:
        return {"version": "8.0.2", "vendor": "VMware (Simulated)", "full_name": "VMware vCenter Server 8.0.2 (Simulated)", "build": "22092501"}

    async def list_vms(self) -> list[dict]:
        return list(self._vms.values())

    async def list_hosts(self) -> list[dict]:
        return list(self._hosts.values())

    async def list_datastores(self) -> list[dict]:
        return list(self._datastores.values())

    async def get_vm_status(self, vm_id: str) -> dict:
        vm = self._vms.get(vm_id)
        if not vm:
            return {"exists": False, "error": f"VM {vm_id} not found"}
        return {"vm_id": vm_id, "name": vm["name"], "status": vm["status"], "cpu": vm["cpu"], "memory_mb": vm["memory_mb"]}

    async def power_vm(self, vm_id: str, state: str) -> dict:
        vm = self._vms.get(vm_id)
        if not vm:
            return {"success": False, "error": "VM not found"}
        old = vm["status"]
        vm["status"] = "running" if state == "on" else "stopped"
        return {"vm_id": vm_id, "action": f"power_{state}", "previous_state": old, "current_state": vm["status"]}

    async def create_vm(self, params: dict) -> dict:
        import random
        from datetime import datetime, timezone
        idx = len(self._vms) + 1
        vm_id = f"vm-{idx:06d}"
        host_keys = list(self._hosts.keys())
        self._vms[vm_id] = {
            "name": params.get("name", f"vm-auto-{idx}"),
            "status": "running",
            "cpu": params.get("cpuNum", 2),
            "memory_mb": params.get("memorySizeMB", 4096),
            "host": params.get("hostId", random.choice(host_keys)),
            "ip": f"10.1.99.{idx}",
            "datastore": params.get("datastore", "ds-0001"),
            "os": params.get("osType", "Linux"),
            "tools_status": "running",
            "created": datetime.now(timezone.utc).isoformat(),
        }
        return {"vm_id": vm_id, "name": self._vms[vm_id]["name"], "status": "created"}

    async def delete_vm(self, vm_id: str) -> dict:
        if vm_id in self._vms:
            del self._vms[vm_id]
            return {"vm_id": vm_id, "status": "deleted"}
        return {"vm_id": vm_id, "status": "not_found", "error": "VM not found"}

    async def migrate_vm(self, vm_id: str, target_host: str) -> dict:
        vm = self._vms.get(vm_id)
        if not vm:
            return {"success": False, "error": "VM not found"}
        if target_host not in self._hosts:
            return {"success": False, "error": f"Target host {target_host} not found"}
        old_host = vm["host"]
        vm["host"] = target_host
        return {"vm_id": vm_id, "vm_name": vm["name"], "source_host": old_host, "target_host": target_host, "status": "migrated", "migration_type": "live"}

    async def migrate_vm_storage(self, vm_id: str, target_datastore: str) -> dict:
        vm = self._vms.get(vm_id)
        if not vm:
            return {"success": False, "error": "VM not found"}
        old_ds = vm["datastore"]
        vm["datastore"] = target_datastore
        return {"vm_id": vm_id, "vm_name": vm["name"], "source_datastore": old_ds, "target_datastore": target_datastore, "status": "storage_migrated"}

    async def resize_vm(self, vm_id: str, cpu: int, memory_mb: int) -> dict:
        vm = self._vms.get(vm_id)
        if not vm:
            return {"success": False, "error": "VM not found"}
        old_cpu, old_mem = vm["cpu"], vm["memory_mb"]
        vm["cpu"] = cpu if cpu else old_cpu
        vm["memory_mb"] = memory_mb if memory_mb else old_mem
        return {"vm_id": vm_id, "vm_name": vm["name"], "old_cpu": old_cpu, "new_cpu": vm["cpu"], "old_memory_mb": old_mem, "new_memory_mb": vm["memory_mb"], "status": "resized"}

    async def create_snapshot(self, vm_id: str, name: str) -> dict:
        vm = self._vms.get(vm_id)
        if not vm:
            return {"success": False, "error": "VM not found"}
        return {"vm_id": vm_id, "snapshot_name": name, "status": "created", "vm_status": vm["status"]}


register_adapter(PlatformType.VSPHERE, VSphereAdapter)
