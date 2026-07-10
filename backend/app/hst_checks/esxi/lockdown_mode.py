"""ESXi lockdown mode check."""
from __future__ import annotations
from typing import Any
from app.hst_checks.base import BaseHstCheck, CheckResult, CheckStatus, Severity
from app.hst_checks import register
from pyVmomi import vim


class EsxiLockdownCheck(BaseHstCheck):
    check_id = "ESXI-LOCK-001"
    check_name = "ESXi 锁定模式"
    description = "检查 ESXi 锁定模式是否启用（安全要求）"
    severity = Severity.MEDIUM
    category = "esxi"

    async def execute(self, si: Any, target: str) -> CheckResult:
        container = si.content.viewManager.CreateContainerView(
            si.content.rootFolder, [vim.HostSystem], True
        )
        for host in container.view:
            if host.name == target:
                lockdown = host.config.lockdownMode if host.config else False
                if lockdown:
                    return CheckResult(check_id=self.check_id, check_name=self.check_name, target=target, status=CheckStatus.PASS, actual_value="enabled", expected_value="enabled")
                return CheckResult(check_id=self.check_id, check_name=self.check_name, target=target, status=CheckStatus.WARNING, actual_value="disabled", expected_value="enabled", reason="Lockdown mode is disabled", fix_suggestion="Enable lockdown mode: Host -> Configure -> Security Profile -> Lockdown Mode")
        return CheckResult(check_id=self.check_id, check_name=self.check_name, target=target, status=CheckStatus.ERROR, reason=f"Host '{target}' not found")


register(EsxiLockdownCheck())
