"""VM memory usage check."""
from __future__ import annotations
from typing import Any
from app.hst_checks.base import BaseHstCheck, CheckResult, CheckStatus, Severity
from app.hst_checks import register
from pyVmomi import vim


class VmMemoryCheck(BaseHstCheck):
    check_id = "VM-MEM-001"
    check_name = "VM 内存使用率"
    description = "检查虚拟机内存使用率"
    severity = Severity.MEDIUM
    category = "vm"

    async def execute(self, si: Any, target: str) -> CheckResult:
        container = si.content.viewManager.CreateContainerView(
            si.content.rootFolder, [vim.VirtualMachine], True
        )
        for vm in container.view:
            if vm.name == target:
                qs = vm.summary.quickStats
                total_mb = vm.config.hardware.memoryMB if vm.config else 0
                used_mb = qs.guestMemoryUsage if qs else 0
                pct = round(used_mb / total_mb * 100, 1) if total_mb > 0 else 0
                return CheckResult(
                    check_id=self.check_id, check_name=self.check_name,
                    target=target, status=CheckStatus.PASS if pct < 85 else CheckStatus.WARNING,
                    actual_value=f"{pct}% ({used_mb} MB)",
                    reason=f"Memory: {pct}% ({used_mb}/{total_mb} MB)",
                )
        return CheckResult(check_id=self.check_id, check_name=self.check_name, target=target, status=CheckStatus.ERROR, reason=f"VM '{target}' not found")


register(VmMemoryCheck())
