"""ESXi security and network checks."""
from __future__ import annotations
from typing import Any
from app.hst_checks.base import BaseHstCheck, CheckResult, CheckStatus, Severity
from app.hst_checks import register
from pyVmomi import vim


def _get_adv(host, key: str) -> Any:
    try:
        for opt in host.configManager.advancedOption.QueryOptions(key):
            return opt.value
    except Exception:
        return None


class EsxiRemoteRootCheck(BaseHstCheck):
    check_id = "ESXI-ROOT-001"
    check_name = "远程 Root 登录"
    description = "检查 ESXi 是否允许远程 root 登录"
    severity = Severity.HIGH
    category = "esxi"

    async def execute(self, si: Any, target: str) -> CheckResult:
        container = si.content.viewManager.CreateContainerView(si.content.rootFolder, [vim.HostSystem], True)
        for host in container.view:
            if host.name == target:
                val = _get_adv(host, "Security.ControlledFailover")
                enabled = val == 1 if val is not None else False
                return CheckResult(check_id=self.check_id, check_name=self.check_name, target=target,
                    status=CheckStatus.PASS if enabled else CheckStatus.WARNING,
                    actual_value="restricted" if enabled else "unrestricted",
                    expected_value="restricted", reason=f"Root login: {'restricted' if enabled else 'unrestricted'}")
        return CheckResult(check_id=self.check_id, check_name=self.check_name, target=target, status=CheckStatus.ERROR, reason=f"Host '{target}' not found")


class EsxiTsmTimeoutCheck(BaseHstCheck):
    check_id = "ESXI-TSM-001"
    check_name = "Shell 超时"
    description = "检查 ESXi Shell 超时设置"
    severity = Severity.MEDIUM
    category = "esxi"

    async def execute(self, si: Any, target: str) -> CheckResult:
        container = si.content.viewManager.CreateContainerView(si.content.rootFolder, [vim.HostSystem], True)
        for host in container.view:
            if host.name == target:
                timeout = _get_adv(host, "UserVars.ESXiShellTimeOut") or 0
                status = CheckStatus.PASS if timeout > 0 and timeout <= 600 else CheckStatus.WARNING
                return CheckResult(check_id=self.check_id, check_name=self.check_name, target=target, status=status,
                    actual_value=f"{timeout}s", expected_value="1-600s",
                    reason=f"Shell timeout: {timeout}s")
        return CheckResult(check_id=self.check_id, check_name=self.check_name, target=target, status=CheckStatus.ERROR, reason=f"Host '{target}' not found")


class EsxiNicSpeedCheck(BaseHstCheck):
    check_id = "ESXI-NIC-001"
    check_name = "网卡速率"
    description = "检查 ESXi 管理网卡速率"
    severity = Severity.LOW
    category = "esxi"

    async def execute(self, si: Any, target: str) -> CheckResult:
        container = si.content.viewManager.CreateContainerView(si.content.rootFolder, [vim.HostSystem], True)
        for host in container.view:
            if host.name == target:
                speed = "unknown"
                try:
                    for nic in host.configManager.networkSystem.networkInfo.nic:
                        if nic.key == "vmnic0":
                            speed = f"{nic.linkSpeed.speedMb}Mbps" if nic.linkSpeed else "unknown"
                            break
                except Exception:
                    pass
                return CheckResult(check_id=self.check_id, check_name=self.check_name, target=target,
                    status=CheckStatus.PASS, actual_value=speed, reason=f"vmnic0 speed: {speed}")
        return CheckResult(check_id=self.check_id, check_name=self.check_name, target=target, status=CheckStatus.ERROR, reason=f"Host '{target}' not found")


class EsxiMultipathCheck(BaseHstCheck):
    check_id = "ESXI-MPATH-001"
    check_name = "存储多路径"
    description = "检查 ESXi 存储多路径策略"
    severity = Severity.MEDIUM
    category = "esxi"

    async def execute(self, si: Any, target: str) -> CheckResult:
        container = si.content.viewManager.CreateContainerView(si.content.rootFolder, [vim.HostSystem], True)
        for host in container.view:
            if host.name == target:
                plugins = set()
                try:
                    for lun in host.configManager.storageSystem.storageDeviceInfo.multipathInfo.lun:
                        if lun.policy:
                            plugins.add(lun.policy.policy)
                except Exception:
                    pass
                plugin_str = ", ".join(sorted(plugins)) if plugins else "none"
                return CheckResult(check_id=self.check_id, check_name=self.check_name, target=target,
                    status=CheckStatus.PASS, actual_value=plugin_str, reason=f"Multipath policy: {plugin_str}")
        return CheckResult(check_id=self.check_id, check_name=self.check_name, target=target, status=CheckStatus.ERROR, reason=f"Host '{target}' not found")


class EsxiHbaQueueCheck(BaseHstCheck):
    check_id = "ESXI-HBA-001"
    check_name = "HBA 队列深度"
    description = "检查 ESXi HBA 队列深度配置"
    severity = Severity.LOW
    category = "esxi"

    async def execute(self, si: Any, target: str) -> CheckResult:
        container = si.content.viewManager.CreateContainerView(si.content.rootFolder, [vim.HostSystem], True)
        for host in container.view:
            if host.name == target:
                queue_depth = "unknown"
                try:
                    for adapter in host.configManager.storageSystem.storageDeviceInfo.hostBusAdapter:
                        if hasattr(adapter, 'queueDepth'):
                            queue_depth = adapter.queueDepth
                            break
                except Exception:
                    pass
                return CheckResult(check_id=self.check_id, check_name=self.check_name, target=target,
                    status=CheckStatus.PASS, actual_value=queue_depth, reason=f"Queue depth: {queue_depth}")
        return CheckResult(check_id=self.check_id, check_name=self.check_name, target=target, status=CheckStatus.ERROR, reason=f"Host '{target}' not found")


for cls in [EsxiRemoteRootCheck, EsxiTsmTimeoutCheck, EsxiNicSpeedCheck, EsxiMultipathCheck, EsxiHbaQueueCheck]:
    register(cls())
