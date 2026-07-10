"""VM snapshot check."""
from __future__ import annotations
from typing import Any
from app.hst_checks.base import BaseHstCheck, CheckResult, CheckStatus, Severity
from app.hst_checks import register
from pyVmomi import vim


class VmSnapshotCheck(BaseHstCheck):
    check_id = "VM-SNAP-001"
    check_name = "VM 快照检查"
    description = "检查虚拟机快照数量是否过多"
    severity = Severity.MEDIUM
    category = "vm"

    MAX_SNAPSHOTS = 3

    async def execute(self, si: Any, target: str) -> CheckResult:
        container = si.content.viewManager.CreateContainerView(
            si.content.rootFolder, [vim.VirtualMachine], True
        )
        for vm in container.view:
            if vm.name == target:
                count = 0
                if vm.snapshot and vm.snapshot.rootSnapshotList:
                    count = len(vm.snapshot.rootSnapshotList)
                status = CheckStatus.PASS if count <= self.MAX_SNAPSHOTS else CheckStatus.WARNING
                return CheckResult(
                    check_id=self.check_id, check_name=self.check_name,
                    target=target, status=status,
                    actual_value=count, expected_value=f"<= {self.MAX_SNAPSHOTS}",
                    reason=f"Snapshot count: {count}",
                    fix_suggestion="Delete old snapshots to improve performance." if count > self.MAX_SNAPSHOTS else "",
                )
        return CheckResult(check_id=self.check_id, check_name=self.check_name, target=target, status=CheckStatus.ERROR, reason=f"VM '{target}' not found")


register(VmSnapshotCheck())
