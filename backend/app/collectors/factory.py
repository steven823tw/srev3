"""Collector factory — returns the appropriate collector for a given type.

Collector types:
- 'ssh': Linux/Unix servers via paramiko
- 'vmware': VMware vSphere via pyVmomi (replaces PowerShell/PowerCLI)
- 'adapter': Platform adapter collector (FC, vSphere, KVM via existing adapters)
"""
from __future__ import annotations

from app.collectors.base import BaseCollector
from app.collectors.ssh_collector import SSHCollector
from app.collectors.vmware_collector import VMwareCollector
from app.collectors.adapter_collector import AdapterCollector

_COLLECTOR_MAP: dict[str, type[BaseCollector]] = {
    "ssh": SSHCollector,
    "vmware": VMwareCollector,
    "powershell": VMwareCollector,  # Backward compat: 'powershell' maps to vmware
    "adapter": AdapterCollector,
}


def get_collector(collector_type: str, **kwargs) -> BaseCollector:
    """Get a collector instance by type name.

    For 'ssh': defaults to username='root' if not provided.
    For 'vmware': requires host/username/password in kwargs.

    Args:
        collector_type: One of 'ssh', 'vmware'.
        **kwargs: Arguments passed to the collector constructor.

    Returns:
        An instance of the requested collector.

    Raises:
        ValueError: If collector_type is not recognized.
    """
    cls = _COLLECTOR_MAP.get(collector_type)
    if cls is None:
        raise ValueError(
            f"Unknown collector type: '{collector_type}'. "
            f"Available: {list(_COLLECTOR_MAP.keys())}"
        )

    # Provide sensible defaults
    if collector_type == "ssh" and "username" not in kwargs:
        kwargs["username"] = "root"

    return cls(**kwargs)
