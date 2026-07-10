"""ESXi maintenance mode check."""
from __future__ import annotations
from typing import Any
from app.hst_checks.base import BaseHstCheck, CheckResult, CheckStatus, Severity
from app.hst_checks import register
from pyVmomi import vim


class EsxiMaintenanceCheck(BaseHstCheck):
    check_id = "ESXI-MAINT-001"
    check_name = "ESXi 维护模式"
    description = "检查 ESXi 主机是否处于维护模式"
    severity = Severity.MEDIUM
    category = "esxi"

    async def execute(self, si: Any, target: str) -> CheckResult:
        container = si.content.viewManager.CreateContainerView(
            si.content.rootFolder, [vim.HostSystem], True
        )
        for host in container.view:
            if host.name == target:
                in_maint = host.runtime.inMaintenanceMode
                if not in_maint:
                    return CheckResult(
                        check_id=self.check_id, check_name=self.check_name,
                        target=target, status=CheckStatus.PASS,
                        actual_value=False, expected_value=False,
                    )
                return CheckResult(
                    check_id=self.check_id, check_name=self.check_name,
                    target=target, status=CheckStatus.WARNING,
                    actual_value=True, expected_value=False,
                    reason="Host is in maintenance mode",
                    fix_suggestion="Exit maintenance mode if not intended.",
                )
        return CheckResult(
            check_id=self.check_id, check_name=self.check_name,
            target=target, status=CheckStatus.ERROR,
            reason=f"Host '{target}' not found",
        )


register(EsxiMaintenanceCheck())
