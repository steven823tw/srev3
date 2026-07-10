"""ESXi NTP sync check."""
from __future__ import annotations
from typing import Any
from app.hst_checks.base import BaseHstCheck, CheckResult, CheckStatus, Severity
from app.hst_checks import register
from pyVmomi import vim


class EsxiNtpCheck(BaseHstCheck):
    check_id = "ESXI-NTP-001"
    check_name = "ESXi NTP 同步"
    description = "检查 ESXi NTP 时间同步是否正常"
    severity = Severity.MEDIUM
    category = "esxi"

    async def execute(self, si: Any, target: str) -> CheckResult:
        container = si.content.viewManager.CreateContainerView(
            si.content.rootFolder, [vim.HostSystem], True
        )
        for host in container.view:
            if host.name == target:
                ntp_running = False
                ntp_configured = False
                try:
                    dt = host.configManager.dateTimeSystem
                    if dt:
                        ntp_configured = bool(dt.dateTimeInfo.ntpConfig.server)
                        for svc in host.config.service.service:
                            if svc.key == "ntpd" and svc.running:
                                ntp_running = True
                                break
                except Exception:
                    pass
                if ntp_running and ntp_configured:
                    return CheckResult(check_id=self.check_id, check_name=self.check_name, target=target, status=CheckStatus.PASS, actual_value="running", expected_value="running")
                elif ntp_configured and not ntp_running:
                    return CheckResult(check_id=self.check_id, check_name=self.check_name, target=target, status=CheckStatus.WARNING, actual_value="configured but not running", expected_value="running", reason="NTP servers configured but ntpd not running")
                else:
                    return CheckResult(check_id=self.check_id, check_name=self.check_name, target=target, status=CheckStatus.WARNING, actual_value="not configured", expected_value="configured", reason="NTP not configured", fix_suggestion="Configure NTP: Host -> Configure -> Time Configuration -> NTP Settings")
        return CheckResult(check_id=self.check_id, check_name=self.check_name, target=target, status=CheckStatus.ERROR, reason=f"Host '{target}' not found")


register(EsxiNtpCheck())
