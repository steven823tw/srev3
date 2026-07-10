"""ESXi CPU usage check."""
from __future__ import annotations
from typing import Any
from app.hst_checks.base import BaseHstCheck, CheckResult, CheckStatus, Severity
from app.hst_checks import register
from pyVmomi import vim


class EsxiCpuCheck(BaseHstCheck):
    check_id = "ESXI-CPU-001"
    check_name = "ESXi CPU 使用率"
    description = "检查 ESXi 主机 CPU 使用率是否超过阈值"
    severity = Severity.HIGH
    category = "esxi"

    async def execute(self, si: Any, target: str) -> CheckResult:
        container = si.content.viewManager.CreateContainerView(
            si.content.rootFolder, [vim.HostSystem], True
        )
        for host in container.view:
            if host.name == target:
                qs = host.summary.quickStats
                cores = host.hardware.cpuInfo.numCpuCores if host.hardware else 0
                usage_mhz = qs.overallCpuUsage if qs else 0
                total_mhz = cores * (host.hardware.cpuInfo.hz / 1000000) if host.hardware and cores > 0 else 0
                pct = round(usage_mhz / total_mhz * 100, 1) if total_mhz > 0 else 0
                status = CheckStatus.PASS if pct < 80 else CheckStatus.WARNING if pct < 95 else CheckStatus.CRITICAL
                return CheckResult(
                    check_id=self.check_id, check_name=self.check_name,
                    target=target, status=status,
                    actual_value=f"{pct}% ({usage_mhz} MHz)",
                    expected_value="< 80%",
                    reason=f"CPU usage: {pct}% ({usage_mhz}/{total_mhz} MHz, {cores} cores)",
                )
        return CheckResult(check_id=self.check_id, check_name=self.check_name, target=target, status=CheckStatus.ERROR, reason=f"Host '{target}' not found")


register(EsxiCpuCheck())
