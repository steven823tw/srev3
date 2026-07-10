"""HST Check Registry — auto-discovers and registers all health checks."""
from __future__ import annotations

from typing import Any

from app.hst_checks.base import BaseHstCheck

_REGISTRY: dict[str, BaseHstCheck] = {}


def register(check: BaseHstCheck) -> None:
    """Register a health check instance."""
    _REGISTRY[check.check_id] = check


def get_check(check_id: str) -> BaseHstCheck | None:
    """Get a registered check by ID."""
    return _REGISTRY.get(check_id)


def list_checks(category: str | None = None) -> list[BaseHstCheck]:
    """List all registered checks, optionally filtered by category."""
    checks = list(_REGISTRY.values())
    if category:
        checks = [c for c in checks if c.category == category]
    return sorted(checks, key=lambda c: c.check_id)


def list_categories() -> list[str]:
    """List all registered categories."""
    return sorted(set(c.category for c in _REGISTRY.values()))


def auto_discover() -> None:
    """Import all check modules to trigger registration."""
    # ESXi checks
    import app.hst_checks.esxi.connection
    import app.hst_checks.esxi.maintenance
    import app.hst_checks.esxi.cpu_usage
    import app.hst_checks.esxi.memory_usage
    import app.hst_checks.esxi.version
    import app.hst_checks.esxi.ssh_enabled
    import app.hst_checks.esxi.ntp_sync
    import app.hst_checks.esxi.lockdown_mode
    import app.hst_checks.esxi.advanced_settings
    import app.hst_checks.esxi.hardware
    import app.hst_checks.esxi.network_security

    # VM checks
    import app.hst_checks.vm.power_state
    import app.hst_checks.vm.cpu_usage
    import app.hst_checks.vm.memory_usage
    import app.hst_checks.vm.snapshot_count
    import app.hst_checks.vm.tools_version
    import app.hst_checks.vm.config
    import app.hst_checks.vm.hardware
    import app.hst_checks.vm.security

    # Datastore checks
    import app.hst_checks.datastore.capacity
    import app.hst_checks.datastore.usage
    import app.hst_checks.datastore.health

    # Cluster checks
    import app.hst_checks.cluster.ha_enabled
    import app.hst_checks.cluster.drs_enabled
    import app.hst_checks.cluster.config
