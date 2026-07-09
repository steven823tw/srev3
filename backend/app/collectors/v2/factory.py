"""V2 Collector Factory — returns the appropriate collector for a given type.

Collector types:
- 'ssh' / 'ssh_linux': Linux/Unix servers via asyncssh
- 'vmware' / 'vsphere': VMware vSphere via platform adapter
- 'api': REST API platforms (FusionCompute, CNware, OpenStack) via HTTP
- 'adapter': Generic adapter-based collector for any V4 PlatformAdapter

Registration::

    CollectorFactory.register("custom", MyCollector)

Platform auto-detection::

    collector = CollectorFactory.create_for_platform("ssh_linux")  # -> SSHCollector
    collector = CollectorFactory.create_for_platform("vsphere")     # -> AdapterCollector
"""
from __future__ import annotations

from typing import Any

import structlog

from app.collectors.v2.base import BaseCollector, SSHCollector

logger = structlog.get_logger(__name__)


class CollectorFactory:
    """Collector factory with registry.

    Maintains a mapping of collector type names to collector classes,
    and provides platform-aware auto-detection.
    """

    _registry: dict[str, type[BaseCollector]] = {}

    # Platform type → default collector type mapping
    _PLATFORM_MAP: dict[str, str] = {
        "ssh_linux": "ssh",
        "ssh": "ssh",
        "vmware": "adapter",
        "vsphere": "adapter",
        "fusioncompute": "api",
        "cnware": "api",
        "openstack": "api",
        "kvm": "ssh",
        "physical": "ssh",
        "storage_array": "api",
        "network": "api",
    }

    # ------------------------------------------------------------------
    # Registration
    # ------------------------------------------------------------------

    @classmethod
    def register(
        cls,
        name: str,
        collector_cls: type[BaseCollector],
    ) -> None:
        """Register a collector class under a given name.

        Args:
            name: Collector type identifier (e.g. 'ssh', 'custom').
            collector_cls: A BaseCollector subclass.

        Raises:
            TypeError: If collector_cls is not a BaseCollector subclass.
        """
        if not issubclass(collector_cls, BaseCollector):
            raise TypeError(
                f"{collector_cls.__name__} must be a subclass of BaseCollector"
            )
        cls._registry[name] = collector_cls
        logger.info("collector_registered", name=name, cls=collector_cls.__name__)

    # ------------------------------------------------------------------
    # Instantiation
    # ------------------------------------------------------------------

    @classmethod
    def get_collector(cls, collector_type: str, **kwargs: Any) -> BaseCollector:
        """Get a collector instance by type name.

        Args:
            collector_type: Registered collector type name.
            **kwargs: Arguments passed to the collector constructor.

        Returns:
            An instance of the requested collector.

        Raises:
            ValueError: If collector_type is not recognized.
        """
        cls._ensure_defaults_registered()
        collector_cls = cls._registry.get(collector_type)
        if collector_cls is None:
            raise ValueError(
                f"Unknown collector type: '{collector_type}'. "
                f"Available: {list(cls._registry.keys())}"
            )
        return collector_cls(**kwargs)

    @classmethod
    def create_for_platform(
        cls,
        platform_type: str,
        adapter: Any = None,
        credentials: dict[str, Any] | None = None,
    ) -> BaseCollector:
        """Return appropriate collector for a platform type.

        Auto-detects the right collector based on platform type:
        - ssh_linux/ssh → SSHCollector
        - vsphere/vmware → AdapterCollector (requires adapter)
        - fusioncompute/openstack/cnware → APICollector
        - Falls back to SSHCollector for unknown platforms.

        Args:
            platform_type: Platform type string (e.g. 'vsphere', 'ssh_linux').
            adapter: Optional PlatformAdapter instance (for adapter-based collectors).
            credentials: Optional credential dict (for SSHCollectors).

        Returns:
            Appropriate BaseCollector instance.
        """
        cls._ensure_defaults_registered()

        credentials = credentials or {}
        credentials["platform_type"] = platform_type

        collector_type = cls._PLATFORM_MAP.get(platform_type, "ssh")

        if collector_type == "adapter":
            if adapter is None:
                raise ValueError(
                    f"Platform '{platform_type}' requires a PlatformAdapter. "
                    "Pass adapter=... to create_for_platform()."
                )
            from app.collectors.v2.base import AdapterCollector
            return AdapterCollector(adapter)

        if collector_type == "api":
            from app.collectors.v2.api_collector import APICollector
            http_client = kwargs_http_client(credentials)
            return APICollector(http_client=http_client, platform_type=platform_type)

        # Default: SSH
        return SSHCollector.from_credentials(credentials)

    # ------------------------------------------------------------------
    # Introspection
    # ------------------------------------------------------------------

    @classmethod
    def list_available(cls) -> list[str]:
        """List all registered collector type names."""
        cls._ensure_defaults_registered()
        return list(cls._registry.keys())

    @classmethod
    def list_platform_types(cls) -> list[str]:
        """List all known platform type mappings."""
        return list(cls._PLATFORM_MAP.keys())

    # ------------------------------------------------------------------
    # Internal
    # ------------------------------------------------------------------

    @classmethod
    def _ensure_defaults_registered(cls) -> None:
        """Register built-in collectors on first access."""
        if not cls._registry:
            from app.collectors.v2.api_collector import APICollector
            cls._registry["ssh"] = SSHCollector
            cls._registry["api"] = APICollector
            # 'adapter' is not registered — it's created on-the-fly via AdapterCollector


def kwargs_http_client(credentials: dict[str, Any]) -> Any:
    """Build a PlatformHTTPClient from credential dict.

    Args:
        credentials: Dict with 'base_url', 'token', 'verify_ssl', etc.

    Returns:
        PlatformHTTPClient instance.
    """
    from app.adapters.http_client import PlatformHTTPClient

    base_url = credentials.get("base_url", "")
    if not base_url:
        # Try constructing from host/port
        host = credentials.get("host", "")
        port = credentials.get("port", 443)
        scheme = "https" if port == 443 else "http"
        base_url = f"{scheme}://{host}:{port}" if host else ""

    if not base_url:
        raise ValueError(
            "Cannot create HTTP collector: no 'base_url' or 'host' in credentials."
        )

    client = PlatformHTTPClient(
        base_url=base_url,
        verify_ssl=credentials.get("verify_ssl", False),
        timeout=credentials.get("timeout", 30),
    )
    token = credentials.get("token") or credentials.get("password")
    if token:
        client.set_auth_header("Authorization", f"Bearer {token}")
    return client
