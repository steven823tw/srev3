"""标准化数据模型 + 状态映射

将各平台返回的异构 VM / Host / Datastore 数据归一化为统一结构，
并提供 STATUS_MAP 将平台原生状态字符串映射到 SRE 内部统一状态。
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import structlog

logger = structlog.get_logger(__name__)

# ----------------------------------------------------------------------
# 统一状态枚举（字符串常量）
# ----------------------------------------------------------------------

STATUS_RUNNING = "running"
STATUS_STOPPED = "stopped"
STATUS_SUSPENDED = "suspended"
STATUS_ERROR = "error"
STATUS_UNKNOWN = "unknown"
STATUS_MAINTENANCE = "maintenance"
STATUS_CREATING = "creating"
STATUS_DELETING = "deleting"
STATUS_MIGRATING = "migrating"
STATUS_RESIZING = "resizing"
STATUS_REBUILDING = "rebuilding"
STATUS_PAUSED = "paused"
STATUS_SHELVED = "shelved"
STATUS_RESCUED = "rescued"
STATUS_RESUMED = "resumed"


# ----------------------------------------------------------------------
# 平台 → 统一状态映射表
# ----------------------------------------------------------------------

STATUS_MAP: dict[str, dict[str, str]] = {
    "vsphere": {
        "POWERED_ON": STATUS_RUNNING,
        "POWERED_OFF": STATUS_STOPPED,
        "SUSPENDED": STATUS_SUSPENDED,
    },
    "fusioncompute": {
        "ACTIVE": STATUS_RUNNING,
        "STOPPED": STATUS_STOPPED,
        "SUSPENDED": STATUS_SUSPENDED,
        "ERROR": STATUS_ERROR,
        "DELETING": STATUS_DELETING,
        "CREATING": STATUS_CREATING,
        "REBOOTING": STATUS_RUNNING,
        "MIGRATING": STATUS_MIGRATING,
        "RESIZING": STATUS_RESIZING,
        "REBUILDING": STATUS_REBUILDING,
        "PAUSED": STATUS_PAUSED,
    },
    "cnware": {
        "running": STATUS_RUNNING,
        "stopped": STATUS_STOPPED,
        "suspended": STATUS_SUSPENDED,
        "error": STATUS_ERROR,
        "creating": STATUS_CREATING,
        "deleting": STATUS_DELETING,
        "migrating": STATUS_MIGRATING,
        "resizing": STATUS_RESIZING,
        "paused": STATUS_PAUSED,
    },
    "openstack": {
        "ACTIVE": STATUS_RUNNING,
        "SHUTOFF": STATUS_STOPPED,
        "SUSPENDED": STATUS_SUSPENDED,
        "ERROR": STATUS_ERROR,
        "PAUSED": STATUS_PAUSED,
        "SHELVED": STATUS_SHELVED,
        "SHELVED_OFFLOADED": STATUS_SHELVED,
        "RESCUED": STATUS_RESCUED,
        "RESUMED": STATUS_RESUMED,
        "BUILD": STATUS_CREATING,
        "DELETING": STATUS_DELETING,
        "MIGRATING": STATUS_MIGRATING,
        "RESIZE": STATUS_RESIZING,
        "REBUILD": STATUS_REBUILDING,
        "VERIFY_RESIZE": STATUS_RESIZING,
    },
    "kvm": {
        "running": STATUS_RUNNING,
        "shut off": STATUS_STOPPED,
        "paused": STATUS_PAUSED,
        "in shutdown": STATUS_STOPPED,
        "crashed": STATUS_ERROR,
        "pmsuspended": STATUS_SUSPENDED,
    },
}


def normalize_status(platform: str, raw_status: str) -> str:
    """将平台原生状态映射到 SRE 统一状态。

    Args:
        platform: 平台标识（小写，如 ``"vsphere"``）。
        raw_status: 平台返回的原始状态字符串。

    Returns:
        统一状态字符串；未匹配时返回 ``STATUS_UNKNOWN``。
    """
    platform_map = STATUS_MAP.get(platform.lower())
    if platform_map is None:
        logger.warning(
            "unknown_platform_for_status",
            platform=platform,
            raw_status=raw_status,
        )
        return STATUS_UNKNOWN

    normalized = platform_map.get(raw_status)
    if normalized is None:
        # 尝试大小写不敏感匹配
        for key, value in platform_map.items():
            if key.lower() == raw_status.lower():
                return value
        logger.warning(
            "unmapped_status",
            platform=platform,
            raw_status=raw_status,
        )
        return STATUS_UNKNOWN

    return normalized


# ----------------------------------------------------------------------
# 标准化数据模型
# ----------------------------------------------------------------------


@dataclass
class NormalizedVM:
    """标准化虚拟机模型。

    所有平台适配器在返回 VM 数据前应转换为该结构，
    以保证上层服务层 / API 层处理逻辑一致。
    """

    # 必填字段
    id: str
    name: str
    status: str  # 统一状态（已 normalize）

    # 可选字段
    platform: str = ""  # 平台标识
    platform_raw_status: str = ""  # 平台原始状态字符串
    host_id: str = ""
    host_name: str = ""
    datastore_id: str = ""
    datastore_name: str = ""
    cpu: int = 0
    memory_mb: int = 0
    disk_gb: int = 0
    ip_addresses: list[str] = field(default_factory=list)
    mac_addresses: list[str] = field(default_factory=list)
    guest_os: str = ""
    guest_os_family: str = ""  # linux / windows / other
    tools_status: str = ""
    firmware: str = ""  # bios / uefi
    pool_id: str = ""
    pool_name: str = ""
    tenant_id: str = ""
    tenant_name: str = ""
    project_id: str = ""
    project_name: str = ""
    created_at: str = ""
    updated_at: str = ""
    metadata: dict[str, str] = field(default_factory=dict)
    tags: list[str] = field(default_factory=list)
    raw: dict[str, Any] = field(default_factory=dict)  # 平台原始完整数据

    def to_dict(self) -> dict[str, Any]:
        """序列化为字典。"""
        return {
            "id": self.id,
            "name": self.name,
            "status": self.status,
            "platform": self.platform,
            "platform_raw_status": self.platform_raw_status,
            "host_id": self.host_id,
            "host_name": self.host_name,
            "datastore_id": self.datastore_id,
            "datastore_name": self.datastore_name,
            "cpu": self.cpu,
            "memory_mb": self.memory_mb,
            "disk_gb": self.disk_gb,
            "ip_addresses": self.ip_addresses,
            "mac_addresses": self.mac_addresses,
            "guest_os": self.guest_os,
            "guest_os_family": self.guest_os_family,
            "tools_status": self.tools_status,
            "firmware": self.firmware,
            "pool_id": self.pool_id,
            "pool_name": self.pool_name,
            "tenant_id": self.tenant_id,
            "tenant_name": self.tenant_name,
            "project_id": self.project_id,
            "project_name": self.project_name,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "metadata": self.metadata,
            "tags": self.tags,
        }


@dataclass
class NormalizedHost:
    """标准化物理宿主机模型。"""

    # 必填字段
    id: str
    name: str
    status: str  # running / stopped / maintenance / error / unknown

    # 可选字段
    platform: str = ""
    management_ip: str = ""
    cluster_id: str = ""
    cluster_name: str = ""
    datacenter_id: str = ""
    datacenter_name: str = ""
    cpu_model: str = ""
    cpu_cores: int = 0
    cpu_threads: int = 0
    cpu_mhz: int = 0
    memory_mb: int = 0
    memory_used_mb: int = 0
    vm_count: int = 0
    vm_running_count: int = 0
    hypervisor_type: str = ""  # vmware / kvm / xen / hyperv
    hypervisor_version: str = ""
    vendor: str = ""
    model: str = ""
    serial_number: str = ""
    os_version: str = ""
    bios_version: str = ""
    maintenance_mode: bool = False
    powered_on: bool = True
    connection_state: str = ""  # connected / disconnected / not_responding
    created_at: str = ""
    updated_at: str = ""
    metadata: dict[str, str] = field(default_factory=dict)
    tags: list[str] = field(default_factory=list)
    raw: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        """序列化为字典。"""
        return {
            "id": self.id,
            "name": self.name,
            "status": self.status,
            "platform": self.platform,
            "management_ip": self.management_ip,
            "cluster_id": self.cluster_id,
            "cluster_name": self.cluster_name,
            "datacenter_id": self.datacenter_id,
            "datacenter_name": self.datacenter_name,
            "cpu_model": self.cpu_model,
            "cpu_cores": self.cpu_cores,
            "cpu_threads": self.cpu_threads,
            "cpu_mhz": self.cpu_mhz,
            "memory_mb": self.memory_mb,
            "memory_used_mb": self.memory_used_mb,
            "vm_count": self.vm_count,
            "vm_running_count": self.vm_running_count,
            "hypervisor_type": self.hypervisor_type,
            "hypervisor_version": self.hypervisor_version,
            "vendor": self.vendor,
            "model": self.model,
            "serial_number": self.serial_number,
            "os_version": self.os_version,
            "bios_version": self.bios_version,
            "maintenance_mode": self.maintenance_mode,
            "powered_on": self.powered_on,
            "connection_state": self.connection_state,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "metadata": self.metadata,
            "tags": self.tags,
        }


@dataclass
class NormalizedDatastore:
    """标准化数据存储模型。"""

    # 必填字段
    id: str
    name: str
    status: str  # available / normal / error / degraded / unknown

    # 可选字段
    platform: str = ""
    datastore_type: str = ""  # VMFS / NFS / vSAN / Ceph / local / other
    capacity_gb: float = 0.0
    free_gb: float = 0.0
    used_gb: float = 0.0
    provisioning_type: str = ""  # thin / thick
    shared: bool = True
    local: bool = False
    multiple_host_access: bool = True
    datacenter_id: str = ""
    datacenter_name: str = ""
    cluster_id: str = ""
    cluster_name: str = ""
    host_ids: list[str] = field(default_factory=list)
    vm_count: int = 0
    storage_policy: str = ""
    iops_limit: int = 0
    mbps_limit: int = 0
    created_at: str = ""
    updated_at: str = ""
    metadata: dict[str, str] = field(default_factory=dict)
    raw: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        """序列化为字典。"""
        return {
            "id": self.id,
            "name": self.name,
            "status": self.status,
            "platform": self.platform,
            "datastore_type": self.datastore_type,
            "capacity_gb": self.capacity_gb,
            "free_gb": self.free_gb,
            "used_gb": self.used_gb,
            "provisioning_type": self.provisioning_type,
            "shared": self.shared,
            "local": self.local,
            "multiple_host_access": self.multiple_host_access,
            "datacenter_id": self.datacenter_id,
            "datacenter_name": self.datacenter_name,
            "cluster_id": self.cluster_id,
            "cluster_name": self.cluster_name,
            "host_ids": self.host_ids,
            "vm_count": self.vm_count,
            "storage_policy": self.storage_policy,
            "iops_limit": self.iops_limit,
            "mbps_limit": self.mbps_limit,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "metadata": self.metadata,
        }
