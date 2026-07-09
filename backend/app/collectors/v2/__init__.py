"""V2 Collector framework — SREv4 collector abstraction.

Supports two collection strategies:
1. **AdapterCollector** — uses a V4 PlatformAdapter for collection
2. **SSHCollector** — direct SSH collection (Linux/SSH platforms)
3. **APICollector** — REST API collection (FusionCompute/CNware/OpenStack)

Usage::

    from app.collectors.v2.factory import CollectorFactory

    # By platform type
    collector = CollectorFactory.create_for_platform("ssh_linux")
    result = await collector.collect("192.168.1.1", "cat /proc/cpuinfo")

    # Direct registration
    CollectorFactory.register("custom", MyCollector)
    collector = CollectorFactory.get_collector("custom")
"""
from app.collectors.v2.base import BaseCollector, CollectResult
from app.collectors.v2.factory import CollectorFactory
from app.collectors.v2.ssh_collector import SSHCollector
from app.collectors.v2.api_collector import APICollector

__all__ = [
    "BaseCollector",
    "CollectResult",
    "CollectorFactory",
    "SSHCollector",
    "APICollector",
]
