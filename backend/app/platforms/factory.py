"""Platform Adapter Factory

Selects and instantiates the correct platform adapter based on the
platform type string stored in asset records and platform configurations.

The factory maintains a registry of adapter classes and can return
the appropriate adapter for any given platform type.
"""
from __future__ import annotations

from typing import Any

import structlog

from app.platforms import PlatformAdapter, PlatformType

logger = structlog.get_logger(__name__)

# Lazy-loaded adapter registry
_adapter_classes: dict[PlatformType, type[PlatformAdapter]] = {}



def _ensure_adapters_loaded() -> None:
    """Auto-import all adapter modules to trigger registration."""
    if _adapter_classes:
        return
    import importlib
    for mod_name in ["app.platforms.ssh_adapter", "app.platforms.vsphere_adapter", "app.platforms.kvm_adapter", "app.platforms.fusioncompute_adapter"]:
        try:
            importlib.import_module(mod_name)
        except ImportError:
            pass


def register_adapter(platform_type: PlatformType, cls: type[PlatformAdapter]) -> None:
    """Register an adapter class for a platform type."""
    _adapter_classes[platform_type] = cls
    logger.debug("adapter_registered", platform=platform_type.value, cls=cls.__name__)


def get_adapter(
    platform_type: str | PlatformType,
    config: dict[str, Any] | None = None,
) -> PlatformAdapter:
    """Get the appropriate adapter for a platform type.

    Args:
        platform_type: Platform type string (e.g. "vsphere", "kvm", "ssh_linux").
        config: Optional configuration dict for the adapter.

    Returns:
        An instance of the matching PlatformAdapter.

    Raises:
        ValueError: If no adapter is registered for the platform type.
    """
    _ensure_adapters_loaded()
    if isinstance(platform_type, str):
        platform_type = PlatformType(platform_type)

    cls = _adapter_classes.get(platform_type)
    if cls is None:
        raise ValueError(
            f"No adapter registered for platform type '{platform_type.value}'. "
            f"Registered: {[p.value for p in _adapter_classes]}"
        )

    return cls(config=config)


def get_adapter_for_asset(asset_platform: str, asset_type: str | None = None) -> PlatformType:
    """Determine the correct PlatformType for an asset record.

    Maps the asset's platform and type strings to a PlatformType enum,
    which is used to select the appropriate adapter.

    Args:
        asset_platform: The platform string from Asset.platform (e.g. "vSphere").
        asset_type: The asset type string from Asset.asset_type (e.g. "vm").

    Returns:
        The PlatformType for adapter selection.
    """
    mapping = {
        "vSphere": PlatformType.VSPHERE,
        "OpenStack": PlatformType.KVM,
        "Kubernetes": PlatformType.KUBERNETES,
        "Physical": PlatformType.SSH_LINUX,
        "Other": PlatformType.SSH_LINUX,
    }
    return mapping.get(asset_platform, PlatformType.SSH_LINUX)


def list_available_adapters() -> list[str]:
    """List all registered platform adapter type names."""
    return [p.value for p in _adapter_classes]
