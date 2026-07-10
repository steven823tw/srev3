"""Datastore usage check."""
from __future__ import annotations
from typing import Any
from app.hst_checks.base import BaseHstCheck, CheckResult, CheckStatus, Severity
from app.hst_checks import register
from pyVmomi import vim


class DatastoreUsageCheck(BaseHstCheck):
    check_id = "DS-USAGE-001"
    check_name = "数据存储使用率"
    description = "检查数据存储使用率是否超过阈值"
    severity = Severity.HIGH
    category = "datastore"

    async def execute(self, si: Any, target: str) -> CheckResult:
        container = si.content.viewManager.CreateContainerView(
            si.content.rootFolder, [vim.Datastore], True
        )
        for ds in container.view:
            if ds.name == target:
                cap = ds.summary.capacity // (1024**3) if ds.summary else 0
                free = ds.summary.freeSpace // (1024**3) if ds.summary else 0
                used = cap - free
                pct = round(used / cap * 100, 1) if cap > 0 else 0
                status = CheckStatus.PASS if pct < 75 else CheckStatus.WARNING if pct < 90 else CheckStatus.CRITICAL
                return CheckResult(
                    check_id=self.check_id, check_name=self.check_name,
                    target=target, status=status,
                    actual_value=f"{pct}% ({used}/{cap} GB)",
                    expected_value="< 75%",
                    reason=f"Usage: {pct}% ({used}/{cap} GB)",
                )
        return CheckResult(check_id=self.check_id, check_name=self.check_name, target=target, status=CheckStatus.ERROR, reason=f"Datastore '{target}' not found")


register(DatastoreUsageCheck())
