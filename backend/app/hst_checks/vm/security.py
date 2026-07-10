"""VM security and network checks."""
from __future__ import annotations
from typing import Any
from app.hst_checks.base import BaseHstCheck, CheckResult, CheckStatus, Severity
from app.hst_checks import register
from pyVmomi import vim


class VmScsiControllerCheck(BaseHstCheck):
    check_id = "VM-SCSI-001"
    check_name = "SCSI 控制器类型"
    description = "检查虚拟机 SCSI 控制器类型"
    severity = Severity.LOW
    category = "vm"

    async def execute(self, si: Any, target: str) -> CheckResult:
        container = si.content.viewManager.CreateContainerView(si.content.rootFolder, [vim.VirtualMachine], True)
        for vm in container.view:
            if vm.name == target:
                controllers = []
                try:
                    for dev in vm.config.hardware.device:
                        if isinstance(dev, vim.vm.device.VirtualSCSIController):
                            controllers.append(type(dev).__name__)
                except Exception:
                    pass
                ctrl_str = ", ".join(controllers) if controllers else "none"
                return CheckResult(check_id=self.check_id, check_name=self.check_name, target=target,
                    status=CheckStatus.PASS, actual_value=ctrl_str, reason=f"SCSI controllers: {ctrl_str}")
        return CheckResult(check_id=self.check_id, check_name=self.check_name, target=target, status=CheckStatus.ERROR, reason=f"VM '{target}' not found")


class VmCopyPasteCheck(BaseHstCheck):
    check_id = "VM-CLIP-001"
    check_name = "剪贴板共享"
    description = "检查虚拟机是否禁用剪贴板共享（安全要求）"
    severity = Severity.LOW
    category = "vm"

    async def execute(self, si: Any, target: str) -> CheckResult:
        container = si.content.viewManager.CreateContainerView(si.content.rootFolder, [vim.VirtualMachine], True)
        for vm in container.view:
            if vm.name == target:
                # Check if copy-paste is disabled via extraConfig
                disabled = True
                try:
                    for opt in vm.config.extraConfig or []:
                        if opt.key == "isolation.tools.copy.disable" and opt.value == "false":
                            disabled = False
                except Exception:
                    pass
                status = CheckStatus.PASS if disabled else CheckStatus.WARNING
                return CheckResult(check_id=self.check_id, check_name=self.check_name, target=target, status=status,
                    actual_value="disabled" if disabled else "enabled", expected_value="disabled",
                    reason=f"Copy-paste: {'disabled' if disabled else 'enabled'}")
        return CheckResult(check_id=self.check_id, check_name=self.check_name, target=target, status=CheckStatus.ERROR, reason=f"VM '{target}' not found")


class VmConnectedCdromCheck(BaseHstCheck):
    check_id = "VM-CDROM-001"
    check_name = "CD-ROM 连接状态"
    description = "检查虚拟机 CD-ROM 是否断开（安全要求）"
    severity = Severity.LOW
    category = "vm"

    async def execute(self, si: Any, target: str) -> CheckResult:
        container = si.content.viewManager.CreateContainerView(si.content.rootFolder, [vim.VirtualMachine], True)
        for vm in container.view:
            if vm.name == target:
                connected = False
                try:
                    for dev in vm.config.hardware.device:
                        if isinstance(dev, vim.vm.device.VirtualCdrom) and dev.connectable.connected:
                            connected = True
                            break
                except Exception:
                    pass
                status = CheckStatus.PASS if not connected else CheckStatus.WARNING
                return CheckResult(check_id=self.check_id, check_name=self.check_name, target=target, status=status,
                    actual_value="connected" if connected else "disconnected", expected_value="disconnected",
                    reason=f"CD-ROM: {'connected' if connected else 'disconnected'}")
        return CheckResult(check_id=self.check_id, check_name=self.check_name, target=target, status=CheckStatus.ERROR, reason=f"VM '{target}' not found")


class VmMaxCpuCheck(BaseHstCheck):
    check_id = "VM-MAXCPU-001"
    check_name = "CPU 使用上限"
    description = "检查虚拟机 CPU 使用上限配置"
    severity = Severity.LOW
    category = "vm"

    async def execute(self, si: Any, target: str) -> CheckResult:
        container = si.content.viewManager.CreateContainerView(si.content.rootFolder, [vim.VirtualMachine], True)
        for vm in container.view:
            if vm.name == target:
                limit = "unlimited"
                try:
                    l = vm.config.cpuAllocation.limit if vm.config else -1
                    limit = f"{l} MHz" if l > 0 else "unlimited"
                except Exception:
                    pass
                return CheckResult(check_id=self.check_id, check_name=self.check_name, target=target,
                    status=CheckStatus.PASS, actual_value=limit, reason=f"CPU limit: {limit}")
        return CheckResult(check_id=self.check_id, check_name=self.check_name, target=target, status=CheckStatus.ERROR, reason=f"VM '{target}' not found")


class VmMaxMemCheck(BaseHstCheck):
    check_id = "VM-MAXMEM-001"
    check_name = "内存使用上限"
    description = "检查虚拟机内存使用上限配置"
    severity = Severity.LOW
    category = "vm"

    async def execute(self, si: Any, target: str) -> CheckResult:
        container = si.content.viewManager.CreateContainerView(si.content.rootFolder, [vim.VirtualMachine], True)
        for vm in container.view:
            if vm.name == target:
                limit = "unlimited"
                try:
                    l = vm.config.memoryAllocation.limit if vm.config else -1
                    limit = f"{l} MB" if l > 0 else "unlimited"
                except Exception:
                    pass
                return CheckResult(check_id=self.check_id, check_name=self.check_name, target=target,
                    status=CheckStatus.PASS, actual_value=limit, reason=f"Memory limit: {limit}")
        return CheckResult(check_id=self.check_id, check_name=self.check_name, target=target, status=CheckStatus.ERROR, reason=f"VM '{target}' not found")


for cls in [VmScsiControllerCheck, VmCopyPasteCheck, VmConnectedCdromCheck, VmMaxCpuCheck, VmMaxMemCheck]:
    register(cls())
