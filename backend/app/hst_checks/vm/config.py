"""VM configuration checks — multiple checks in one file."""
from __future__ import annotations
from typing import Any
from app.hst_checks.base import BaseHstCheck, CheckResult, CheckStatus, Severity
from app.hst_checks import register
from pyVmomi import vim


class VmHardwareVersionCheck(BaseHstCheck):
    check_id = "VM-HW-001"
    check_name = "VM 硬件版本"
    description = "检查虚拟机硬件版本是否为最新"
    severity = Severity.LOW
    category = "vm"

    MIN_VERSION = 14

    async def execute(self, si: Any, target: str) -> CheckResult:
        container = si.content.viewManager.CreateContainerView(si.content.rootFolder, [vim.VirtualMachine], True)
        for vm in container.view:
            if vm.name == target:
                version = vm.config.version if vm.config else "unknown"
                try:
                    ver_num = int(version.replace("vmx-", ""))
                    status = CheckStatus.PASS if ver_num >= self.MIN_VERSION else CheckStatus.WARNING
                except (ValueError, AttributeError):
                    ver_num = 0
                    status = CheckStatus.WARNING
                return CheckResult(check_id=self.check_id, check_name=self.check_name, target=target, status=status,
                    actual_value=version, expected_value=f">= vmx-{self.MIN_VERSION}",
                    reason=f"Hardware version: {version}")
        return CheckResult(check_id=self.check_id, check_name=self.check_name, target=target, status=CheckStatus.ERROR, reason=f"VM '{target}' not found")


class VmCpuReservationCheck(BaseHstCheck):
    check_id = "VM-CPU-RES-001"
    check_name = "CPU 预留配置"
    description = "检查虚拟机 CPU 预留设置"
    severity = Severity.LOW
    category = "vm"

    async def execute(self, si: Any, target: str) -> CheckResult:
        container = si.content.viewManager.CreateContainerView(si.content.rootFolder, [vim.VirtualMachine], True)
        for vm in container.view:
            if vm.name == target:
                reservation = 0
                try:
                    reservation = vm.config.cpuAllocation.reservation if vm.config else 0
                except Exception:
                    pass
                status = CheckStatus.PASS if reservation > 0 else CheckStatus.WARNING
                return CheckResult(check_id=self.check_id, check_name=self.check_name, target=target, status=status,
                    actual_value=f"{reservation} MHz", expected_value="> 0 MHz",
                    reason=f"CPU reservation: {reservation} MHz")
        return CheckResult(check_id=self.check_id, check_name=self.check_name, target=target, status=CheckStatus.ERROR, reason=f"VM '{target}' not found")


class VmMemoryReservationCheck(BaseHstCheck):
    check_id = "VM-MEM-RES-001"
    check_name = "内存预留配置"
    description = "检查虚拟机内存预留设置"
    severity = Severity.LOW
    category = "vm"

    async def execute(self, si: Any, target: str) -> CheckResult:
        container = si.content.viewManager.CreateContainerView(si.content.rootFolder, [vim.VirtualMachine], True)
        for vm in container.view:
            if vm.name == target:
                reservation = 0
                try:
                    reservation = vm.config.memoryAllocation.reservation if vm.config else 0
                except Exception:
                    pass
                status = CheckStatus.PASS if reservation > 0 else CheckStatus.WARNING
                return CheckResult(check_id=self.check_id, check_name=self.check_name, target=target, status=status,
                    actual_value=f"{reservation} MB", expected_value="> 0 MB",
                    reason=f"Memory reservation: {reservation} MB")
        return CheckResult(check_id=self.check_id, check_name=self.check_name, target=target, status=CheckStatus.ERROR, reason=f"VM '{target}' not found")


class VmDiskThinProvisionCheck(BaseHstCheck):
    check_id = "VM-DISK-001"
    check_name = "磁盘瘦分配"
    description = "检查虚拟机磁盘是否使用瘦分配"
    severity = Severity.LOW
    category = "vm"

    async def execute(self, si: Any, target: str) -> CheckResult:
        container = si.content.viewManager.CreateContainerView(si.content.rootFolder, [vim.VirtualMachine], True)
        for vm in container.view:
            if vm.name == target:
                thin_count = 0
                thick_count = 0
                try:
                    for dev in vm.config.hardware.device:
                        if isinstance(dev, vim.vm.device.VirtualDisk):
                            if hasattr(dev.backing, 'thinProvisioned') and dev.backing.thinProvisioned:
                                thin_count += 1
                            else:
                                thick_count += 1
                except Exception:
                    pass
                total = thin_count + thick_count
                status = CheckStatus.PASS if thin_count > 0 else CheckStatus.WARNING
                return CheckResult(check_id=self.check_id, check_name=self.check_name, target=target, status=status,
                    actual_value=f"thin={thin_count}, thick={thick_count}", expected_value="thin preferred",
                    reason=f"Disks: {thin_count} thin, {thick_count} thick")
        return CheckResult(check_id=self.check_id, check_name=self.check_name, target=target, status=CheckStatus.ERROR, reason=f"VM '{target}' not found")


class VmTimeSyncCheck(BaseHstCheck):
    check_id = "VM-TIME-001"
    check_name = "时间同步"
    description = "检查虚拟机是否启用时间同步"
    severity = Severity.LOW
    category = "vm"

    async def execute(self, si: Any, target: str) -> CheckResult:
        container = si.content.viewManager.CreateContainerView(si.content.rootFolder, [vim.VirtualMachine], True)
        for vm in container.view:
            if vm.name == target:
                sync = False
                try:
                    sync = vm.config.tools.syncTimeWithHost if vm.config else False
                except Exception:
                    pass
                status = CheckStatus.PASS if sync else CheckStatus.WARNING
                return CheckResult(check_id=self.check_id, check_name=self.check_name, target=target, status=status,
                    actual_value="enabled" if sync else "disabled", expected_value="enabled",
                    reason=f"Time sync: {'enabled' if sync else 'disabled'}")
        return CheckResult(check_id=self.check_id, check_name=self.check_name, target=target, status=CheckStatus.ERROR, reason=f"VM '{target}' not found")


class VmSecureBootCheck(BaseHstCheck):
    check_id = "VM-SEC-001"
    check_name = "安全启动"
    description = "检查虚拟机是否启用安全启动"
    severity = Severity.LOW
    category = "vm"

    async def execute(self, si: Any, target: str) -> CheckResult:
        container = si.content.viewManager.CreateContainerView(si.content.rootFolder, [vim.VirtualMachine], True)
        for vm in container.view:
            if vm.name == target:
                secure = False
                try:
                    secure = vm.config.firmware == "efi" and vm.config.bootOptions.efiSecureBootEnabled
                except Exception:
                    pass
                status = CheckStatus.PASS if secure else CheckStatus.WARNING
                return CheckResult(check_id=self.check_id, check_name=self.check_name, target=target, status=status,
                    actual_value="enabled" if secure else "disabled", expected_value="enabled",
                    reason=f"Secure boot: {'enabled' if secure else 'disabled'}")
        return CheckResult(check_id=self.check_id, check_name=self.check_name, target=target, status=CheckStatus.ERROR, reason=f"VM '{target}' not found")


# Register all checks
for cls in [VmHardwareVersionCheck, VmCpuReservationCheck, VmMemoryReservationCheck,
            VmDiskThinProvisionCheck, VmTimeSyncCheck, VmSecureBootCheck]:
    register(cls())
