"""ESXi advanced settings checks — multiple checks in one file."""
from __future__ import annotations
from typing import Any
from app.hst_checks.base import BaseHstCheck, CheckResult, CheckStatus, Severity
from app.hst_checks import register
from pyVmomi import vim


def _get_advanced_setting(host, key: str) -> Any:
    """Get an advanced setting value from a host."""
    try:
        for opt in host.configManager.advancedOption.QueryOptions(key):
            return opt.value
    except Exception:
        return None


class EsxiNtpServersCheck(BaseHstCheck):
    check_id = "ESXI-NTP-002"
    check_name = "NTP 服务器配置"
    description = "检查 ESXi 是否配置了至少两个 NTP 服务器"
    severity = Severity.MEDIUM
    category = "esxi"

    async def execute(self, si: Any, target: str) -> CheckResult:
        container = si.content.viewManager.CreateContainerView(si.content.rootFolder, [vim.HostSystem], True)
        for host in container.view:
            if host.name == target:
                servers = []
                try:
                    servers = host.configManager.dateTimeSystem.dateTimeInfo.ntpConfig.server
                except Exception:
                    pass
                count = len(servers) if servers else 0
                status = CheckStatus.PASS if count >= 2 else CheckStatus.WARNING
                return CheckResult(check_id=self.check_id, check_name=self.check_name, target=target, status=status,
                    actual_value=count, expected_value=">= 2", reason=f"NTP servers: {count}")
        return CheckResult(check_id=self.check_id, check_name=self.check_name, target=target, status=CheckStatus.ERROR, reason=f"Host '{target}' not found")


class EsxiSyslogCheck(BaseHstCheck):
    check_id = "ESXI-SYSLOG-001"
    check_name = "远程日志配置"
    description = "检查 ESXi 是否配置了远程 syslog 服务器"
    severity = Severity.MEDIUM
    category = "esxi"

    async def execute(self, si: Any, target: str) -> CheckResult:
        container = si.content.viewManager.CreateContainerView(si.content.rootFolder, [vim.HostSystem], True)
        for host in container.view:
            if host.name == target:
                syslog = _get_advanced_setting(host, "Syslog.global.logHost") or ""
                configured = bool(syslog and syslog.strip())
                status = CheckStatus.PASS if configured else CheckStatus.WARNING
                return CheckResult(check_id=self.check_id, check_name=self.check_name, target=target, status=status,
                    actual_value=syslog or "not set", expected_value="configured",
                    reason=f"Syslog server: {syslog or 'not configured'}",
                    fix_suggestion="Configure syslog: Host -> Configure -> Advanced Settings -> Syslog.global.logHost")
        return CheckResult(check_id=self.check_id, check_name=self.check_name, target=target, status=CheckStatus.ERROR, reason=f"Host '{target}' not found")


class EsxiPowerManagementCheck(BaseHstCheck):
    check_id = "ESXI-POWER-001"
    check_name = "电源管理策略"
    description = "检查 ESXi 电源管理策略是否为高性能模式"
    severity = Severity.LOW
    category = "esxi"

    async def execute(self, si: Any, target: str) -> CheckResult:
        container = si.content.viewManager.CreateContainerView(si.content.rootFolder, [vim.HostSystem], True)
        for host in container.view:
            if host.name == target:
                policy = "unknown"
                try:
                    policy = host.configManager.powerSystem.info.policy.key
                except Exception:
                    pass
                high_perf = policy in ("high-performance", "static")
                status = CheckStatus.PASS if high_perf else CheckStatus.WARNING
                return CheckResult(check_id=self.check_id, check_name=self.check_name, target=target, status=status,
                    actual_value=policy, expected_value="high-performance",
                    reason=f"Power policy: {policy}")
        return CheckResult(check_id=self.check_id, check_name=self.check_name, target=target, status=CheckStatus.ERROR, reason=f"Host '{target}' not found")


class EsxiHyperthreadingCheck(BaseHstCheck):
    check_id = "ESXI-HT-001"
    check_name = "超线程配置"
    description = "检查 ESXi 超线程是否启用"
    severity = Severity.LOW
    category = "esxi"

    async def execute(self, si: Any, target: str) -> CheckResult:
        container = si.content.viewManager.CreateContainerView(si.content.rootFolder, [vim.HostSystem], True)
        for host in container.view:
            if host.name == target:
                ht_enabled = False
                try:
                    ht_enabled = host.config.hyperthreading.active if host.config else False
                except Exception:
                    pass
                status = CheckStatus.PASS if ht_enabled else CheckStatus.WARNING
                return CheckResult(check_id=self.check_id, check_name=self.check_name, target=target, status=status,
                    actual_value="enabled" if ht_enabled else "disabled", expected_value="enabled",
                    reason=f"Hyperthreading: {'enabled' if ht_enabled else 'disabled'}")
        return CheckResult(check_id=self.check_id, check_name=self.check_name, target=target, status=CheckStatus.ERROR, reason=f"Host '{target}' not found")


class EsxiFirewallCheck(BaseHstCheck):
    check_id = "ESXI-FW-001"
    check_name = "防火墙默认策略"
    description = "检查 ESXi 防火墙默认入站策略"
    severity = Severity.MEDIUM
    category = "esxi"

    async def execute(self, si: Any, target: str) -> CheckResult:
        container = si.content.viewManager.CreateContainerView(si.content.rootFolder, [vim.HostSystem], True)
        for host in container.view:
            if host.name == target:
                default_action = "unknown"
                try:
                    fw = host.configManager.firewallSystem
                    if fw:
                        default_action = fw.firewallInfo.defaultAction
                except Exception:
                    pass
                status = CheckStatus.PASS if default_action == "drop" else CheckStatus.WARNING
                return CheckResult(check_id=self.check_id, check_name=self.check_name, target=target, status=status,
                    actual_value=default_action, expected_value="drop",
                    reason=f"Default inbound: {default_action}")
        return CheckResult(check_id=self.check_id, check_name=self.check_name, target=target, status=CheckStatus.ERROR, reason=f"Host '{target}' not found")


class EsxiLockdownModeCheck(BaseHstCheck):
    check_id = "ESXI-LOCK-002"
    check_name = "严格锁定模式"
    description = "检查 ESXi 是否启用严格锁定模式"
    severity = Severity.HIGH
    category = "esxi"

    async def execute(self, si: Any, target: str) -> CheckResult:
        container = si.content.viewManager.CreateContainerView(si.content.rootFolder, [vim.HostSystem], True)
        for host in container.view:
            if host.name == target:
                lockdown = False
                try:
                    lockdown = host.config.lockdownMode if host.config else False
                except Exception:
                    pass
                status = CheckStatus.PASS if lockdown else CheckStatus.WARNING
                return CheckResult(check_id=self.check_id, check_name=self.check_name, target=target, status=status,
                    actual_value="enabled" if lockdown else "disabled", expected_value="enabled")
        return CheckResult(check_id=self.check_id, check_name=self.check_name, target=target, status=CheckStatus.ERROR, reason=f"Host '{target}' not found")


class EsxiScratchConfigCheck(BaseHstCheck):
    check_id = "ESXI-SCRATCH-001"
    check_name = "Scratch 配置"
    description = "检查 ESXi 是否配置了持久化 Scratch 分区"
    severity = Severity.LOW
    category = "esxi"

    async def execute(self, si: Any, target: str) -> CheckResult:
        container = si.content.viewManager.CreateContainerView(si.content.rootFolder, [vim.HostSystem], True)
        for host in container.view:
            if host.name == target:
                scratch = _get_advanced_setting(host, "ScratchConfig.ConfiguredScratchLocation") or ""
                configured = bool(scratch and scratch.strip())
                status = CheckStatus.PASS if configured else CheckStatus.WARNING
                return CheckResult(check_id=self.check_id, check_name=self.check_name, target=target, status=status,
                    actual_value=scratch or "not set", expected_value="configured",
                    reason=f"Scratch: {scratch or 'not configured'}")
        return CheckResult(check_id=self.check_id, check_name=self.check_name, target=target, status=CheckStatus.ERROR, reason=f"Host '{target}' not found")


class EsxiDiskTimeoutCheck(BaseHstCheck):
    check_id = "ESXI-DISK-001"
    check_name = "磁盘超时配置"
    description = "检查 ESXi 磁盘 I/O 超时设置"
    severity = Severity.LOW
    category = "esxi"

    async def execute(self, si: Any, target: str) -> CheckResult:
        container = si.content.viewManager.CreateContainerView(si.content.rootFolder, [vim.HostSystem], True)
        for host in container.view:
            if host.name == target:
                timeout = _get_advanced_setting(host, "Disk.DeviceIOTimeout") or 30
                status = CheckStatus.PASS if timeout >= 30 else CheckStatus.WARNING
                return CheckResult(check_id=self.check_id, check_name=self.check_name, target=target, status=status,
                    actual_value=timeout, expected_value=">= 30s",
                    reason=f"Disk I/O timeout: {timeout}s")
        return CheckResult(check_id=self.check_id, check_name=self.check_name, target=target, status=CheckStatus.ERROR, reason=f"Host '{target}' not found")


# Register all checks
for cls in [EsxiNtpServersCheck, EsxiSyslogCheck, EsxiPowerManagementCheck, EsxiHyperthreadingCheck,
            EsxiFirewallCheck, EsxiLockdownModeCheck, EsxiScratchConfigCheck, EsxiDiskTimeoutCheck]:
    register(cls())
