"""VM tools version check."""
from __future__ import annotations
from typing import Any
from app.hst_checks.base import BaseHstCheck, CheckResult, CheckStatus, Severity
from app.hst_checks import register
from pyVmomi import vim


class VmToolsCheck(BaseHstCheck):
    check_id = "VM-TOOLS-001"
    check_name = "VM Tools 版本"
    description = "检查 VMware Tools 是否安装且为最新版本"
    severity = Severity.LOW
    category = "vm"

    async def execute(self, si: Any, target: str) -> CheckResult:
        container = si.content.viewManager.CreateContainerView(
            si.content.rootFolder, [vim.VirtualMachine], True
        )
        for vm in container.view:
            if vm.name == target:
                tools_status = vm.guest.toolsStatus if vm.guest else "unknown"
                tools_version = vm.guest.toolsVersion if vm.guest else "unknown"
                installed = tools_status in ("toolsOk", "toolsOld")
                if installed and tools_status == "toolsOk":
                    return CheckResult(check_id=self.check_id, check_name=self.check_name, target=target, status=CheckStatus.PASS, actual_value=f"v{tools_version}", reason=f"VMware Tools v{tools_version} installed")
                elif installed and tools_status == "toolsOld":
                    return CheckResult(check_id=self.check_id, check_name=self.check_name, target=target, status=CheckStatus.WARNING, actual_value=f"v{tools_version} (outdated)", reason=f"VMware Tools v{tools_version} is outdated", fix_suggestion="Update VMware Tools to the latest version.")
                else:
                    return CheckResult(check_id=self.check_id, check_name=self.check_name, target=target, status=CheckStatus.WARNING, actual_value="not installed", reason="VMware Tools not installed", fix_suggestion="Install VMware Tools: VM -> Install VMware Tools")
        return CheckResult(check_id=self.check_id, check_name=self.check_name, target=target, status=CheckStatus.ERROR, reason=f"VM '{target}' not found")


register(VmToolsCheck())
