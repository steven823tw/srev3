"""ESXi hardware and BIOS checks."""
from __future__ import annotations
from typing import Any
from app.hst_checks.base import BaseHstCheck, CheckResult, CheckStatus, Severity
from app.hst_checks import register
from pyVmomi import vim


class EsxiBiosVersionCheck(BaseHstCheck):
    check_id = "ESXI-BIOS-001"
    check_name = "BIOS 版本"
    description = "检查 ESXi 主机 BIOS 版本信息"
    severity = Severity.LOW
    category = "esxi"

    async def execute(self, si: Any, target: str) -> CheckResult:
        container = si.content.viewManager.CreateContainerView(si.content.rootFolder, [vim.HostSystem], True)
        for host in container.view:
            if host.name == target:
                bios = "unknown"
                try:
                    bios = host.hardware.biosInfo.biosVersion if host.hardware and host.hardware.biosInfo else "unknown"
                except Exception:
                    pass
                return CheckResult(check_id=self.check_id, check_name=self.check_name, target=target, status=CheckStatus.PASS, actual_value=bios, reason=f"BIOS: {bios}")
        return CheckResult(check_id=self.check_id, check_name=self.check_name, target=target, status=CheckStatus.ERROR, reason=f"Host '{target}' not found")


class EsxiNumaCheck(BaseHstCheck):
    check_id = "ESXI-NUMA-001"
    check_name = "NUMA 配置"
    description = "检查 ESXi NUMA 配置"
    severity = Severity.LOW
    category = "esxi"

    async def execute(self, si: Any, target: str) -> CheckResult:
        container = si.content.viewManager.CreateContainerView(si.content.rootFolder, [vim.HostSystem], True)
        for host in container.view:
            if host.name == target:
                numa_nodes = 1
                try:
                    if host.hardware and host.hardware.cpuInfo:
                        numa_nodes = host.hardware.cpuInfo.numCpuPackages
                except Exception:
                    pass
                return CheckResult(check_id=self.check_id, check_name=self.check_name, target=target, status=CheckStatus.PASS, actual_value=numa_nodes, reason=f"NUMA nodes: {numa_nodes}")
        return CheckResult(check_id=self.check_id, check_name=self.check_name, target=target, status=CheckStatus.ERROR, reason=f"Host '{target}' not found")


class EsxiHardwareCheck(BaseHstCheck):
    check_id = "ESXI-HW-001"
    check_name = "硬件信息"
    description = "检查 ESXi 主机硬件型号和厂商"
    severity = Severity.LOW
    category = "esxi"

    async def execute(self, si: Any, target: str) -> CheckResult:
        container = si.content.viewManager.CreateContainerView(si.content.rootFolder, [vim.HostSystem], True)
        for host in container.view:
            if host.name == target:
                model = "unknown"
                vendor = "unknown"
                try:
                    model = host.hardware.systemInfo.model if host.hardware else "unknown"
                    vendor = host.hardware.systemInfo.vendor if host.hardware else "unknown"
                except Exception:
                    pass
                return CheckResult(check_id=self.check_id, check_name=self.check_name, target=target, status=CheckStatus.PASS, actual_value=f"{vendor} {model}", reason=f"Hardware: {vendor} {model}")
        return CheckResult(check_id=self.check_id, check_name=self.check_name, target=target, status=CheckStatus.ERROR, reason=f"Host '{target}' not found")


for cls in [EsxiBiosVersionCheck, EsxiNumaCheck, EsxiHardwareCheck]:
    register(cls())
