"""Datastore type and health checks."""
from __future__ import annotations
from typing import Any
from app.hst_checks.base import BaseHstCheck, CheckResult, CheckStatus, Severity
from app.hst_checks import register
from pyVmomi import vim


class DatastoreTypeCheck(BaseHstCheck):
    check_id = "DS-TYPE-001"
    check_name = "存储类型"
    description = "检查数据存储类型"
    severity = Severity.LOW
    category = "datastore"

    async def execute(self, si: Any, target: str) -> CheckResult:
        container = si.content.viewManager.CreateContainerView(si.content.rootFolder, [vim.Datastore], True)
        for ds in container.view:
            if ds.name == target:
                ds_type = ds.summary.type if ds.summary else "unknown"
                return CheckResult(check_id=self.check_id, check_name=self.check_name, target=target, status=CheckStatus.PASS, actual_value=ds_type, reason=f"Type: {ds_type}")
        return CheckResult(check_id=self.check_id, check_name=self.check_name, target=target, status=CheckStatus.ERROR, reason=f"Datastore '{target}' not found")


class DatastoreAccessibleCheck(BaseHstCheck):
    check_id = "DS-ACCESS-001"
    check_name = "存储可访问性"
    description = "检查数据存储是否可访问"
    severity = Severity.HIGH
    category = "datastore"

    async def execute(self, si: Any, target: str) -> CheckResult:
        container = si.content.viewManager.CreateContainerView(si.content.rootFolder, [vim.Datastore], True)
        for ds in container.view:
            if ds.name == target:
                accessible = ds.summary.accessible if ds.summary else False
                status = CheckStatus.PASS if accessible else CheckStatus.CRITICAL
                return CheckResult(check_id=self.check_id, check_name=self.check_name, target=target, status=status,
                    actual_value="accessible" if accessible else "inaccessible", expected_value="accessible",
                    reason=f"Accessible: {accessible}")
        return CheckResult(check_id=self.check_id, check_name=self.check_name, target=target, status=CheckStatus.ERROR, reason=f"Datastore '{target}' not found")


for cls in [DatastoreTypeCheck, DatastoreAccessibleCheck]:
    register(cls())
