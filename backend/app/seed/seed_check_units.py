"""Seed default check units for inspection system.

Run: python -m app.seed.seed_check_units
"""
from __future__ import annotations
import asyncio
from sqlalchemy import select
from app.core.database import _get_session_factory, _get_engine
from app.models.base import Base
from app.models.check_unit import CheckUnit

DEFAULT_CHECKS = [
    # FusionCompute checks
    {"id": "fc-vm-cpu", "name": "VM CPU 使用率", "category": "cpu", "platform": "fusioncompute", "target_type": "vm",
     "collector_type": "adapter", "collector_cmd": "fusioncompute:vm_cpu",
     "analyzer_type": "threshold", "threshold_config": {"warn": 80, "crit": 95},
     "risk_level": "medium", "default_interval_min": 60, "description": "检查虚拟机CPU使用率是否超过阈值"},
    {"id": "fc-vm-mem", "name": "VM 内存使用率", "category": "memory", "platform": "fusioncompute", "target_type": "vm",
     "collector_type": "adapter", "collector_cmd": "fusioncompute:vm_memory",
     "analyzer_type": "threshold", "threshold_config": {"warn": 85, "crit": 95},
     "risk_level": "medium", "default_interval_min": 60, "description": "检查虚拟机内存使用率是否超过阈值"},
    {"id": "fc-vm-disk", "name": "VM 磁盘容量", "category": "storage", "platform": "fusioncompute", "target_type": "vm",
     "collector_type": "adapter", "collector_cmd": "fusioncompute:vm_disk",
     "analyzer_type": "threshold", "threshold_config": {"warn": 80, "crit": 95},
     "risk_level": "medium", "default_interval_min": 120, "description": "检查虚拟机磁盘容量"},
    {"id": "fc-vm-status", "name": "VM 运行状态", "category": "availability", "platform": "fusioncompute", "target_type": "vm",
     "collector_type": "adapter", "collector_cmd": "fusioncompute:vm_status",
     "analyzer_type": "enum", "expected_values": ["running"],
     "risk_level": "high", "default_interval_min": 10, "description": "检查虚拟机是否正常运行"},
    {"id": "fc-host-cpu", "name": "宿主机 CPU 使用率", "category": "cpu", "platform": "fusioncompute", "target_type": "host",
     "collector_type": "adapter", "collector_cmd": "fusioncompute:host_cpu",
     "analyzer_type": "threshold", "threshold_config": {"warn": 75, "crit": 90},
     "risk_level": "high", "default_interval_min": 30, "description": "检查宿主机CPU使用率"},
    {"id": "fc-host-mem", "name": "宿主机 内存使用率", "category": "memory", "platform": "fusioncompute", "target_type": "host",
     "collector_type": "adapter", "collector_cmd": "fusioncompute:host_memory",
     "analyzer_type": "threshold", "threshold_config": {"warn": 80, "crit": 95},
     "risk_level": "high", "default_interval_min": 30, "description": "检查宿主机内存使用率"},
    {"id": "fc-ds-usage", "name": "数据存储使用率", "category": "storage", "platform": "fusioncompute", "target_type": "datastore",
     "collector_type": "adapter", "collector_cmd": "fusioncompute:ds_usage",
     "analyzer_type": "threshold", "threshold_config": {"warn": 75, "crit": 90},
     "risk_level": "high", "default_interval_min": 120, "description": "检查数据存储空间使用率"},

    # vSphere checks
    {"id": "vc-vm-cpu", "name": "VM CPU 使用率", "category": "cpu", "platform": "vsphere", "target_type": "vm",
     "collector_type": "adapter", "collector_cmd": "vsphere:vm_cpu",
     "analyzer_type": "threshold", "threshold_config": {"warn": 80, "crit": 95},
     "risk_level": "medium", "default_interval_min": 60, "description": "检查虚拟机CPU使用率"},
    {"id": "vc-vm-mem", "name": "VM 内存使用率", "category": "memory", "platform": "vsphere", "target_type": "vm",
     "collector_type": "adapter", "collector_cmd": "vsphere:vm_memory",
     "analyzer_type": "threshold", "threshold_config": {"warn": 85, "crit": 95},
     "risk_level": "medium", "default_interval_min": 60, "description": "检查虚拟机内存使用率"},
    {"id": "vc-vm-disk", "name": "VM 磁盘容量", "category": "storage", "platform": "vsphere", "target_type": "vm",
     "collector_type": "adapter", "collector_cmd": "vsphere:vm_disk",
     "analyzer_type": "threshold", "threshold_config": {"warn": 80, "crit": 95},
     "risk_level": "medium", "default_interval_min": 120, "description": "检查虚拟机磁盘容量"},
    {"id": "vc-vm-status", "name": "VM 运行状态", "category": "availability", "platform": "vsphere", "target_type": "vm",
     "collector_type": "adapter", "collector_cmd": "vsphere:vm_status",
     "analyzer_type": "enum", "expected_values": ["running"],
     "risk_level": "high", "default_interval_min": 10, "description": "检查虚拟机是否正常运行"},
    {"id": "vc-vm-snap", "name": "VM 快照检查", "category": "resource", "platform": "vsphere", "target_type": "vm",
     "collector_type": "adapter", "collector_cmd": "vsphere:vm_snapshot",
     "analyzer_type": "threshold", "threshold_config": {"warn": 3, "crit": 5},
     "risk_level": "medium", "default_interval_min": 360, "description": "检查虚拟机快照数量是否过多"},
    {"id": "vc-host-cpu", "name": "ESXi CPU 使用率", "category": "cpu", "platform": "vsphere", "target_type": "host",
     "collector_type": "adapter", "collector_cmd": "vsphere:host_cpu",
     "analyzer_type": "threshold", "threshold_config": {"warn": 75, "crit": 90},
     "risk_level": "high", "default_interval_min": 30, "description": "检查ESXi主机CPU使用率"},
    {"id": "vc-host-mem", "name": "ESXi 内存使用率", "category": "memory", "platform": "vsphere", "target_type": "host",
     "collector_type": "adapter", "collector_cmd": "vsphere:host_memory",
     "analyzer_type": "threshold", "threshold_config": {"warn": 80, "crit": 95},
     "risk_level": "high", "default_interval_min": 30, "description": "检查ESXi主机内存使用率"},
    {"id": "vc-ds-usage", "name": "数据存储使用率", "category": "storage", "platform": "vsphere", "target_type": "datastore",
     "collector_type": "adapter", "collector_cmd": "vsphere:ds_usage",
     "analyzer_type": "threshold", "threshold_config": {"warn": 75, "crit": 90},
     "risk_level": "high", "default_interval_min": 120, "description": "检查数据存储空间使用率"},
]


async def seed():
    engine = _get_engine()
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    factory = _get_session_factory()
    async with factory() as session:
        # Delete old check units and re-seed
        existing = await session.execute(select(CheckUnit))
        old_count = len(list(existing.scalars().all()))
        if old_count > 0:
            from sqlalchemy import delete
            await session.execute(delete(CheckUnit))
            await session.commit()
            print(f"[INFO] Deleted {old_count} old check units")

        for check in DEFAULT_CHECKS:
            session.add(CheckUnit(**check))
        await session.commit()
        print(f"[OK] Seeded {len(DEFAULT_CHECKS)} check units (adapter collector)")


def main():
    asyncio.run(seed())


if __name__ == "__main__":
    main()
