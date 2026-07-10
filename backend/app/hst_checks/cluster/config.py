"""Cluster configuration checks."""
from __future__ import annotations
from typing import Any
from app.hst_checks.base import BaseHstCheck, CheckResult, CheckStatus, Severity
from app.hst_checks import register
from pyVmomi import vim


class ClusterHaAdmissionControlCheck(BaseHstCheck):
    check_id = "CLUSTER-HA-002"
    check_name = "HA 准入控制"
    description = "检查集群 HA 准入控制是否启用"
    severity = Severity.MEDIUM
    category = "cluster"

    async def execute(self, si: Any, target: str) -> CheckResult:
        container = si.content.viewManager.CreateContainerView(si.content.rootFolder, [vim.ClusterComputeResource], True)
        for cluster in container.view:
            if cluster.name == target:
                ac_enabled = False
                try:
                    ac_enabled = cluster.configurationEx.dasConfig.admissionControlEnabled
                except Exception:
                    pass
                status = CheckStatus.PASS if ac_enabled else CheckStatus.WARNING
                return CheckResult(check_id=self.check_id, check_name=self.check_name, target=target, status=status,
                    actual_value="enabled" if ac_enabled else "disabled", expected_value="enabled",
                    reason=f"Admission control: {'enabled' if ac_enabled else 'disabled'}")
        return CheckResult(check_id=self.check_id, check_name=self.check_name, target=target, status=CheckStatus.ERROR, reason=f"Cluster '{target}' not found")


class ClusterDrsAutomationCheck(BaseHstCheck):
    check_id = "CLUSTER-DRS-002"
    check_name = "DRS 自动化级别"
    description = "检查集群 DRS 自动化级别"
    severity = Severity.LOW
    category = "cluster"

    async def execute(self, si: Any, target: str) -> CheckResult:
        container = si.content.viewManager.CreateContainerView(si.content.rootFolder, [vim.ClusterComputeResource], True)
        for cluster in container.view:
            if cluster.name == target:
                level = "unknown"
                try:
                    level = cluster.configurationEx.drsConfig.defaultVmBehavior.value
                except Exception:
                    pass
                fully_auto = level in ("fullyAutomated", "fullyAutomated")
                status = CheckStatus.PASS if fully_auto else CheckStatus.WARNING
                return CheckResult(check_id=self.check_id, check_name=self.check_name, target=target, status=status,
                    actual_value=level, expected_value="fullyAutomated",
                    reason=f"DRS automation: {level}")
        return CheckResult(check_id=self.check_id, check_name=self.check_name, target=target, status=CheckStatus.ERROR, reason=f"Cluster '{target}' not found")


class ClusterHostCountCheck(BaseHstCheck):
    check_id = "CLUSTER-HOST-001"
    check_name = "集群主机数量"
    description = "检查集群中主机数量是否满足最低要求"
    severity = Severity.MEDIUM
    category = "cluster"

    MIN_HOSTS = 2

    async def execute(self, si: Any, target: str) -> CheckResult:
        container = si.content.viewManager.CreateContainerView(si.content.rootFolder, [vim.ClusterComputeResource], True)
        for cluster in container.view:
            if cluster.name == target:
                count = len(cluster.host)
                status = CheckStatus.PASS if count >= self.MIN_HOSTS else CheckStatus.WARNING
                return CheckResult(check_id=self.check_id, check_name=self.check_name, target=target, status=status,
                    actual_value=count, expected_value=f">= {self.MIN_HOSTS}",
                    reason=f"Hosts: {count}")
        return CheckResult(check_id=self.check_id, check_name=self.check_name, target=target, status=CheckStatus.ERROR, reason=f"Cluster '{target}' not found")


# Register
for cls in [ClusterHaAdmissionControlCheck, ClusterDrsAutomationCheck, ClusterHostCountCheck]:
    register(cls())
