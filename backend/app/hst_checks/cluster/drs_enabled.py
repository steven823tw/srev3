"""Cluster DRS enabled check."""
from __future__ import annotations
from typing import Any
from app.hst_checks.base import BaseHstCheck, CheckResult, CheckStatus, Severity
from app.hst_checks import register
from pyVmomi import vim


class ClusterDrsCheck(BaseHstCheck):
    check_id = "CLUSTER-DRS-001"
    check_name = "集群 DRS 配置"
    description = "检查集群是否启用 DRS (Distributed Resource Scheduler)"
    severity = Severity.MEDIUM
    category = "cluster"

    async def execute(self, si: Any, target: str) -> CheckResult:
        container = si.content.viewManager.CreateContainerView(
            si.content.rootFolder, [vim.ClusterComputeResource], True
        )
        for cluster in container.view:
            if cluster.name == target:
                drs_enabled = False
                try:
                    drs_enabled = bool(cluster.configurationEx.drsConfig.enabled)
                except Exception:
                    pass
                if drs_enabled:
                    return CheckResult(check_id=self.check_id, check_name=self.check_name, target=target, status=CheckStatus.PASS, actual_value="enabled", expected_value="enabled")
                return CheckResult(check_id=self.check_id, check_name=self.check_name, target=target, status=CheckStatus.WARNING, actual_value="disabled", expected_value="enabled", reason="DRS is disabled", fix_suggestion="Enable DRS: Cluster -> Edit -> DRS -> Turn on DRS")
        return CheckResult(check_id=self.check_id, check_name=self.check_name, target=target, status=CheckStatus.ERROR, reason=f"Cluster '{target}' not found")


register(ClusterDrsCheck())
