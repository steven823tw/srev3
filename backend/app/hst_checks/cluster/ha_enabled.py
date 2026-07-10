"""Cluster HA enabled check."""
from __future__ import annotations
from typing import Any
from app.hst_checks.base import BaseHstCheck, CheckResult, CheckStatus, Severity
from app.hst_checks import register
from pyVmomi import vim


class ClusterHaCheck(BaseHstCheck):
    check_id = "CLUSTER-HA-001"
    check_name = "集群 HA 配置"
    description = "检查集群是否启用 HA (High Availability)"
    severity = Severity.HIGH
    category = "cluster"

    async def execute(self, si: Any, target: str) -> CheckResult:
        container = si.content.viewManager.CreateContainerView(
            si.content.rootFolder, [vim.ClusterComputeResource], True
        )
        for cluster in container.view:
            if cluster.name == target:
                ha_enabled = False
                try:
                    ha_enabled = bool(cluster.configurationEx.dasConfig.enabled)
                except Exception:
                    pass
                if ha_enabled:
                    return CheckResult(check_id=self.check_id, check_name=self.check_name, target=target, status=CheckStatus.PASS, actual_value="enabled", expected_value="enabled")
                return CheckResult(check_id=self.check_id, check_name=self.check_name, target=target, status=CheckStatus.WARNING, actual_value="disabled", expected_value="enabled", reason="HA is disabled", fix_suggestion="Enable HA: Cluster -> Edit -> vSphere HA -> Turn on vSphere HA")
        return CheckResult(check_id=self.check_id, check_name=self.check_name, target=target, status=CheckStatus.ERROR, reason=f"Cluster '{target}' not found")


register(ClusterHaCheck())
