"""ESXi version check."""
from __future__ import annotations
from typing import Any
from app.hst_checks.base import BaseHstCheck, CheckResult, CheckStatus, Severity
from app.hst_checks import register
from pyVmomi import vim


class EsxiVersionCheck(BaseHstCheck):
    check_id = "ESXI-VER-001"
    check_name = "ESXi 版本"
    description = "检查 ESXi 版本是否为最新稳定版"
    severity = Severity.MEDIUM
    category = "esxi"

    MIN_VERSION = "7.0"

    async def execute(self, si: Any, target: str) -> CheckResult:
        container = si.content.viewManager.CreateContainerView(
            si.content.rootFolder, [vim.HostSystem], True
        )
        for host in container.view:
            if host.name == target:
                version = host.config.product.version if host.config and host.config.product else "unknown"
                fullName = host.config.product.fullName if host.config and host.config.product else "unknown"
                major_minor = ".".join(version.split(".")[:2]) if version != "unknown" else "0"
                try:
                    ok = float(major_minor) >= float(self.MIN_VERSION)
                except ValueError:
                    ok = False
                status = CheckStatus.PASS if ok else CheckStatus.WARNING
                return CheckResult(
                    check_id=self.check_id, check_name=self.check_name,
                    target=target, status=status,
                    actual_value=fullName, expected_value=f">= {self.MIN_VERSION}",
                    reason=f"ESXi version: {fullName}",
                )
        return CheckResult(check_id=self.check_id, check_name=self.check_name, target=target, status=CheckStatus.ERROR, reason=f"Host '{target}' not found")


register(EsxiVersionCheck())
