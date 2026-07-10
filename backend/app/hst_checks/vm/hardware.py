"""VM disk and network checks."""
from __future__ import annotations
from typing import Any
from app.hst_checks.base import BaseHstCheck, CheckResult, CheckStatus, Severity
from app.hst_checks import register
from pyVmomi import vim


class VmDiskCountCheck(BaseHstCheck):
    check_id = "VM-DISK-CNT-001"
    check_name = "磁盘数量"
    description = "检查虚拟机磁盘数量"
    severity = Severity.LOW
    category = "vm"

    async def execute(self, si: Any, target: str) -> CheckResult:
        container = si.content.viewManager.CreateContainerView(si.content.rootFolder, [vim.VirtualMachine], True)
        for vm in container.view:
            if vm.name == target:
                count = 0
                try:
                    for dev in vm.config.hardware.device:
                        if isinstance(dev, vim.vm.device.VirtualDisk):
                            count += 1
                except Exception:
                    pass
                return CheckResult(check_id=self.check_id, check_name=self.check_name, target=target, status=CheckStatus.PASS, actual_value=count, reason=f"Disks: {count}")
        return CheckResult(check_id=self.check_id, check_name=self.check_name, target=target, status=CheckStatus.ERROR, reason=f"VM '{target}' not found")


class VmNicCountCheck(BaseHstCheck):
    check_id = "VM-NIC-CNT-001"
    check_name = "网卡数量"
    description = "检查虚拟机网卡数量"
    severity = Severity.LOW
    category = "vm"

    async def execute(self, si: Any, target: str) -> CheckResult:
        container = si.content.viewManager.CreateContainerView(si.content.rootFolder, [vim.VirtualMachine], True)
        for vm in container.view:
            if vm.name == target:
                count = 0
                try:
                    for dev in vm.config.hardware.device:
                        if isinstance(dev, vim.vm.device.VirtualEthernetCard):
                            count += 1
                except Exception:
                    pass
                return CheckResult(check_id=self.check_id, check_name=self.check_name, target=target, status=CheckStatus.PASS, actual_value=count, reason=f"NICs: {count}")
        return CheckResult(check_id=self.check_id, check_name=self.check_name, target=target, status=CheckStatus.ERROR, reason=f"VM '{target}' not found")


class VmOsCheck(BaseHstCheck):
    check_id = "VM-OS-001"
    check_name = "操作系统"
    description = "检查虚拟机操作系统类型"
    severity = Severity.LOW
    category = "vm"

    async def execute(self, si: Any, target: str) -> CheckResult:
        container = si.content.viewManager.CreateContainerView(si.content.rootFolder, [vim.VirtualMachine], True)
        for vm in container.view:
            if vm.name == target:
                os_type = "unknown"
                try:
                    os_type = vm.config.guestFullName if vm.config else vm.guest.guestFullName if vm.guest else "unknown"
                except Exception:
                    pass
                return CheckResult(check_id=self.check_id, check_name=self.check_name, target=target, status=CheckStatus.PASS, actual_value=os_type, reason=f"OS: {os_type}")
        return CheckResult(check_id=self.check_id, check_name=self.check_name, target=target, status=CheckStatus.ERROR, reason=f"VM '{target}' not found")


for cls in [VmDiskCountCheck, VmNicCountCheck, VmOsCheck]:
    register(cls())
