"""VM power state check."""
from __future__ import annotations
from typing import Any
from app.hst_checks.base import BaseHstCheck, CheckResult, CheckStatus, Severity
from app.hst_checks import register
from pyVmomi import vim


class VmPowerStateCheck(BaseHstCheck):
    check_id = "VM-POWER-001"
    check_name = "VM 电源状态"
    description = "检查虚拟机电源状态是否符合预期"
    severity = Severity.HIGH
    category = "vm"

    async def execute(self, si: Any, target: str) -> CheckResult:
        container = si.content.viewManager.CreateContainerView(
            si.content.rootFolder, [vim.VirtualMachine], True
        )
        for vm in container.view:
            if vm.name == target:
                state = vm.runtime.powerState
                status_str = "running" if state == vim.VirtualMachinePowerState.poweredOn else "stopped"
                return CheckResult(
                    check_id=self.check_id, check_name=self.check_name,
                    target=target, status=CheckStatus.PASS if status_str == "running" else CheckStatus.WARNING,
                    actual_value=status_str, expected_value="running",
                    reason=f"VM power state: {status_str}",
                )
        return CheckResult(check_id=self.check_id, check_name=self.check_name, target=target, status=CheckStatus.ERROR, reason=f"VM '{target}' not found")


register(VmPowerStateCheck())
