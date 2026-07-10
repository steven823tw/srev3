"""ESXi memory usage check."""
from __future__ import annotations
from typing import Any
from app.hst_checks.base import BaseHstCheck, CheckResult, CheckStatus, Severity
from app.hst_checks import register
from pyVmomi import vim


class EsxiMemoryCheck(BaseHstCheck):
    check_id = "ESXI-MEM-001"
    check_name = "ESXi 内存使用率"
    description = "检查 ESXi 主机内存使用率是否超过阈值"
    severity = Severity.HIGH
    category = "esxi"

    async def execute(self, si: Any, target: str) -> CheckResult:
        container = si.content.viewManager.CreateContainerView(
            si.content.rootFolder, [vim.HostSystem], True
        )
        for host in container.view:
            if host.name == target:
                qs = host.summary.quickStats
                total_mb = host.hardware.memorySize // (1024 * 1024) if host.hardware else 0
                used_mb = qs.overallMemoryUsage if qs else 0
                pct = round(used_mb / total_mb * 100, 1) if total_mb > 0 else 0
                status = CheckStatus.PASS if pct < 80 else CheckStatus.WARNING if pct < 95 else CheckStatus.CRITICAL
                return CheckResult(
                    check_id=self.check_id, check_name=self.check_name,
                    target=target, status=status,
                    actual_value=f"{pct}% ({used_mb} MB)",
                    expected_value="< 80%",
                    reason=f"Memory usage: {pct}% ({used_mb}/{total_mb} MB)",
                )
        return CheckResult(check_id=self.check_id, check_name=self.check_name, target=target, status=CheckStatus.ERROR, reason=f"Host '{target}' not found")


register(EsxiMemoryCheck())
