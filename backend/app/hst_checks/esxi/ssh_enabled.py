"""ESXi SSH enabled check."""
from __future__ import annotations
from typing import Any
from app.hst_checks.base import BaseHstCheck, CheckResult, CheckStatus, Severity
from app.hst_checks import register
from pyVmomi import vim


class EsxiSshCheck(BaseHstCheck):
    check_id = "ESXI-SSH-001"
    check_name = "ESXi SSH 服务状态"
    description = "检查 ESXi SSH 服务是否启用（生产环境应禁用）"
    severity = Severity.MEDIUM
    category = "esxi"

    async def execute(self, si: Any, target: str) -> CheckResult:
        container = si.content.viewManager.CreateContainerView(
            si.content.rootFolder, [vim.HostSystem], True
        )
        for host in container.view:
            if host.name == target:
                ssh_running = False
                try:
                    for svc in host.config.service.service:
                        if svc.key == "TSM-SSH" and svc.running:
                            ssh_running = True
                            break
                except Exception:
                    pass
                if not ssh_running:
                    return CheckResult(check_id=self.check_id, check_name=self.check_name, target=target, status=CheckStatus.PASS, actual_value="stopped", expected_value="stopped")
                return CheckResult(check_id=self.check_id, check_name=self.check_name, target=target, status=CheckStatus.WARNING, actual_value="running", expected_value="stopped", reason="SSH service is running", fix_suggestion="Disable SSH service: services.sh -> TSM-SSH -> Stop")
        return CheckResult(check_id=self.check_id, check_name=self.check_name, target=target, status=CheckStatus.ERROR, reason=f"Host '{target}' not found")


register(EsxiSshCheck())
