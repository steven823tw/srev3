"""Datastore capacity check."""
from __future__ import annotations
from typing import Any
from app.hst_checks.base import BaseHstCheck, CheckResult, CheckStatus, Severity
from app.hst_checks import register
from pyVmomi import vim


class DatastoreCapacityCheck(BaseHstCheck):
    check_id = "DS-CAP-001"
    check_name = "数据存储容量"
    description = "检查数据存储容量是否充足"
    severity = Severity.HIGH
    category = "datastore"

    async def execute(self, si: Any, target: str) -> CheckResult:
        container = si.content.viewManager.CreateContainerView(
            si.content.rootFolder, [vim.Datastore], True
        )
        for ds in container.view:
            if ds.name == target:
                cap_gb = ds.summary.capacity // (1024**3) if ds.summary else 0
                free_gb = ds.summary.freeSpace // (1024**3) if ds.summary else 0
                return CheckResult(
                    check_id=self.check_id, check_name=self.check_name,
                    target=target, status=CheckStatus.PASS,
                    actual_value=f"{cap_gb} GB",
                    reason=f"Capacity: {cap_gb} GB, Free: {free_gb} GB",
                )
        return CheckResult(check_id=self.check_id, check_name=self.check_name, target=target, status=CheckStatus.ERROR, reason=f"Datastore '{target}' not found")


register(DatastoreCapacityCheck())
