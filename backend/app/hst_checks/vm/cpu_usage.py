"""VM CPU usage check."""
from __future__ import annotations
from typing import Any
from app.hst_checks.base import BaseHstCheck, CheckResult, CheckStatus, Severity
from app.hst_checks import register
from pyVmomi import vim


class VmCpuCheck(BaseHstCheck):
    check_id = "VM-CPU-001"
    check_name = "VM CPU 使用率"
    description = "检查虚拟机 CPU 使用率"
    severity = Severity.MEDIUM
    category = "vm"

    async def execute(self, si: Any, target: str) -> CheckResult:
        container = si.content.viewManager.CreateContainerView(
            si.content.rootFolder, [vim.VirtualMachine], True
        )
        for vm in container.view:
            if vm.name == target:
                qs = vm.summary.quickStats
                cores = vm.config.hardware.numCPU if vm.config else 0
                usage_mhz = qs.overallCpuUsage if qs else 0
                return CheckResult(
                    check_id=self.check_id, check_name=self.check_name,
                    target=target, status=CheckStatus.PASS,
                    actual_value=f"{usage_mhz} MHz ({cores} cores)",
                    reason=f"CPU: {usage_mhz} MHz, {cores} cores",
                )
        return CheckResult(check_id=self.check_id, check_name=self.check_name, target=target, status=CheckStatus.ERROR, reason=f"VM '{target}' not found")


register(VmCpuCheck())
