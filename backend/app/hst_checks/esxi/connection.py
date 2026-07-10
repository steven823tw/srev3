"""ESXi host connection check."""
from __future__ import annotations
from typing import Any
from app.hst_checks.base import BaseHstCheck, CheckResult, CheckStatus, Severity
from app.hst_checks import register
from pyVmomi import vim


class EsxiConnectionCheck(BaseHstCheck):
    check_id = "ESXI-CONN-001"
    check_name = "ESXi 连接状态"
    description = "检查 ESXi 主机是否正常连接到 vCenter"
    severity = Severity.CRITICAL
    category = "esxi"

    async def execute(self, si: Any, target: str) -> CheckResult:
        container = si.content.viewManager.CreateContainerView(
            si.content.rootFolder, [vim.HostSystem], True
        )
        for host in container.view:
            if host.name == target:
                state = host.runtime.connectionState
                if state == "connected":
                    return CheckResult(
                        check_id=self.check_id, check_name=self.check_name,
                        target=target, status=CheckStatus.PASS,
                        actual_value="connected", expected_value="connected",
                    )
                return CheckResult(
                    check_id=self.check_id, check_name=self.check_name,
                    target=target, status=CheckStatus.CRITICAL,
                    actual_value=state, expected_value="connected",
                    reason=f"Host connection state: {state}",
                    fix_suggestion="Check network connectivity and vCenter agent on the host.",
                )
        return CheckResult(
            check_id=self.check_id, check_name=self.check_name,
            target=target, status=CheckStatus.ERROR,
            reason=f"Host '{target}' not found",
        )


register(EsxiConnectionCheck())
