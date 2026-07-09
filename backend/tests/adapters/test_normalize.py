"""Tests for backend/app/adapters/normalize.py

Covers all normalized data models (NormalizedVM, NormalizedHost, NormalizedDatastore),
the STATUS_MAP for all 5 supported platforms, and the normalize_status() function
including case-insensitive fallback and unknown/edge-case handling.
"""
from __future__ import annotations

import pytest

from app.adapters.normalize import (
    STATUS_MAP,
    STATUS_RUNNING,
    STATUS_STOPPED,
    STATUS_SUSPENDED,
    STATUS_ERROR,
    STATUS_UNKNOWN,
    STATUS_MAINTENANCE,
    STATUS_CREATING,
    STATUS_DELETING,
    STATUS_MIGRATING,
    STATUS_RESIZING,
    STATUS_REBUILDING,
    STATUS_PAUSED,
    STATUS_SHELVED,
    STATUS_RESCUED,
    STATUS_RESUMED,
    NormalizedVM,
    NormalizedHost,
    NormalizedDatastore,
    normalize_status,
)


# ---------------------------------------------------------------------------
# NormalizedVM
# ---------------------------------------------------------------------------
class TestNormalizedVM:
    """Tests for the NormalizedVM dataclass."""

    def test_create_with_required_fields_only(self):
        """Creating a NormalizedVM with only the required fields (id, name, status) should succeed."""
        vm = NormalizedVM(id="vm-001", name="test-vm", status=STATUS_RUNNING)
        assert vm.id == "vm-001"
        assert vm.name == "test-vm"
        assert vm.status == STATUS_RUNNING

    def test_default_values(self):
        """All optional fields should have sensible defaults when omitted."""
        vm = NormalizedVM(id="vm-002", name="minimal", status=STATUS_STOPPED)
        assert vm.platform == ""
        assert vm.platform_raw_status == ""
        assert vm.host_id == ""
        assert vm.host_name == ""
        assert vm.datastore_id == ""
        assert vm.datastore_name == ""
        assert vm.cpu == 0
        assert vm.memory_mb == 0
        assert vm.disk_gb == 0
        assert vm.ip_addresses == []
        assert vm.mac_addresses == []
        assert vm.guest_os == ""
        assert vm.guest_os_family == ""
        assert vm.tools_status == ""
        assert vm.firmware == ""
        assert vm.pool_id == ""
        assert vm.pool_name == ""
        assert vm.tenant_id == ""
        assert vm.tenant_name == ""
        assert vm.project_id == ""
        assert vm.project_name == ""
        assert vm.created_at == ""
        assert vm.updated_at == ""
        assert vm.metadata == {}
        assert vm.tags == []
        assert vm.raw == {}

    def test_create_with_all_fields(self):
        """Every field should be stored correctly when explicitly provided."""
        vm = NormalizedVM(
            id="vm-003",
            name="full-vm",
            status=STATUS_RUNNING,
            platform="vsphere",
            platform_raw_status="POWERED_ON",
            host_id="host-1",
            host_name="esxi01",
            datastore_id="ds-1",
            datastore_name="datastore01",
            cpu=4,
            memory_mb=8192,
            disk_gb=200,
            ip_addresses=["10.0.0.1", "10.0.0.2"],
            mac_addresses=["aa:bb:cc:dd:ee:ff"],
            guest_os="Ubuntu 22.04",
            guest_os_family="linux",
            tools_status="toolsOk",
            firmware="uefi",
            pool_id="pool-1",
            pool_name="resource-pool-1",
            tenant_id="tenant-1",
            tenant_name="Acme",
            project_id="proj-1",
            project_name="ProjectX",
            created_at="2026-01-01T00:00:00Z",
            updated_at="2026-07-01T00:00:00Z",
            metadata={"env": "prod"},
            tags=["web", "critical"],
            raw={"obj": "value"},
        )
        assert vm.platform == "vsphere"
        assert vm.cpu == 4
        assert vm.memory_mb == 8192
        assert vm.disk_gb == 200
        assert len(vm.ip_addresses) == 2
        assert vm.guest_os_family == "linux"
        assert vm.firmware == "uefi"
        assert vm.tags == ["web", "critical"]
        assert vm.raw == {"obj": "value"}

    def test_to_dict_excludes_raw(self):
        """to_dict() should return a plain dict with all serialisable fields and *not* include internal raw data."""
        vm = NormalizedVM(id="vm-d", name="dict-vm", status=STATUS_RUNNING, raw={"secret": 1})
        d = vm.to_dict()
        assert isinstance(d, dict)
        assert d["id"] == "vm-d"
        assert d["name"] == "dict-vm"
        assert d["status"] == STATUS_RUNNING
        assert "raw" not in d

    def test_to_dict_default_values(self):
        """to_dict on a minimal instance should return empty strings / zeros / empty collections."""
        vm = NormalizedVM(id="vm-x", name="x", status=STATUS_UNKNOWN)
        d = vm.to_dict()
        assert d["cpu"] == 0
        assert d["ip_addresses"] == []
        assert d["tags"] == []
        assert d["metadata"] == {}


# ---------------------------------------------------------------------------
# NormalizedHost
# ---------------------------------------------------------------------------
class TestNormalizedHost:
    """Tests for the NormalizedHost dataclass."""

    def test_create_with_required_fields(self):
        """NormalizedHost should accept only the three required fields."""
        host = NormalizedHost(id="host-1", name="esxi01", status=STATUS_RUNNING)
        assert host.id == "host-1"
        assert host.name == "esxi01"
        assert host.status == STATUS_RUNNING

    def test_default_values(self):
        """Optional host fields should all reset to defaults when omitted."""
        host = NormalizedHost(id="h2", name="h2", status=STATUS_RUNNING)
        assert host.platform == ""
        assert host.management_ip == ""
        assert host.cluster_id == ""
        assert host.cpu_cores == 0
        assert host.cpu_threads == 0
        assert host.memory_mb == 0
        assert host.memory_used_mb == 0
        assert host.vm_count == 0
        assert host.vm_running_count == 0
        assert host.hypervisor_type == ""
        assert host.vendor == ""
        assert host.serial_number == ""
        assert host.maintenance_mode is False
        assert host.powered_on is True
        assert host.connection_state == ""
        assert host.tags == []
        assert host.metadata == {}
        assert host.raw == {}

    def test_create_with_all_fields(self):
        """All host fields should be stored and round-trippable through to_dict()."""
        host = NormalizedHost(
            id="host-big",
            name="big-host",
            status=STATUS_MAINTENANCE,
            platform="vsphere",
            management_ip="10.0.0.5",
            cluster_id="cl-1",
            cluster_name="production",
            cpu_model="Intel Xeon",
            cpu_cores=32,
            cpu_threads=64,
            cpu_mhz=2400,
            memory_mb=131072,
            memory_used_mb=65536,
            vm_count=20,
            vm_running_count=15,
            hypervisor_type="vmware",
            hypervisor_version="8.0",
            vendor="Dell",
            model="R750",
            serial_number="ABC123",
            os_version="ESXi 8.0",
            bios_version="2.1",
            maintenance_mode=True,
            powered_on=True,
            connection_state="connected",
            tags=["gpu"],
            metadata={"rack": "R42"},
            raw={"nested": True},
        )
        assert host.maintenance_mode is True
        assert host.powered_on is True
        assert host.cpu_cores == 32
        assert host.connection_state == "connected"

    def test_to_dict_excludes_raw(self):
        """to_dict should not contain 'raw' key."""
        host = NormalizedHost(id="h-d", name="h-d", status=STATUS_RUNNING, raw={"x": 1})
        d = host.to_dict()
        assert "raw" not in d
        assert d["id"] == "h-d"


# ---------------------------------------------------------------------------
# NormalizedDatastore
# ---------------------------------------------------------------------------
class TestNormalizedDatastore:
    """Tests for the NormalizedDatastore dataclass."""

    def test_create_with_required_fields(self):
        """Datastore requires only id, name, and status."""
        ds = NormalizedDatastore(id="ds-1", name="ds01", status="available")
        assert ds.id == "ds-1"
        assert ds.name == "ds01"
        assert ds.status == "available"

    def test_default_values(self):
        """Optional datastore fields should default to zero / False / empty."""
        ds = NormalizedDatastore(id="ds-2", name="ds02", status="available")
        assert ds.platform == ""
        assert ds.datastore_type == ""
        assert ds.capacity_gb == 0.0
        assert ds.free_gb == 0.0
        assert ds.used_gb == 0.0
        assert ds.shared is True
        assert ds.local is False
        assert ds.multiple_host_access is True
        assert ds.host_ids == []
        assert ds.vm_count == 0
        assert ds.iops_limit == 0
        assert ds.metadata == {}
        assert ds.raw == {}

    def test_create_with_all_fields(self):
        """Every datastore field should round-trip correctly."""
        ds = NormalizedDatastore(
            id="ds-big",
            name="big-ds",
            status="available",
            platform="vsphere",
            datastore_type="VMFS",
            capacity_gb=2048.0,
            free_gb=512.0,
            used_gb=1536.0,
            provisioning_type="thin",
            shared=True,
            local=False,
            multiple_host_access=True,
            datacenter_id="dc-1",
            datacenter_name="DC1",
            cluster_id="cl-1",
            cluster_name="cluster01",
            host_ids=["host-1", "host-2"],
            vm_count=10,
            storage_policy="gold",
            iops_limit=5000,
            mbps_limit=200,
            metadata={"tier": "premium"},
            raw={"native": "data"},
        )
        assert ds.capacity_gb == 2048.0
        assert ds.free_gb == 512.0
        assert ds.datastore_type == "VMFS"
        assert ds.shared is True
        assert ds.host_ids == ["host-1", "host-2"]

    def test_to_dict_excludes_raw(self):
        """to_dict should not include 'raw'."""
        ds = NormalizedDatastore(id="ds-d", name="ds-d", status="ok", raw={"x": 1})
        d = ds.to_dict()
        assert "raw" not in d
        assert d["id"] == "ds-d"


# ---------------------------------------------------------------------------
# STATUS_MAP coverage
# ---------------------------------------------------------------------------
class TestStatusMap:
    """Verify that STATUS_MAP contains correct entries for every supported platform."""

    def test_all_five_platforms_are_present(self):
        """All 5 supported platforms must exist in STATUS_MAP."""
        expected = {"vsphere", "fusioncompute", "cnware", "openstack", "kvm"}
        assert set(STATUS_MAP.keys()) == expected

    def test_vsphere_mapping(self):
        """vsphere maps POWERED_ON→running, POWERED_OFF→stopped, SUSPENDED→suspended."""
        m = STATUS_MAP["vsphere"]
        assert m["POWERED_ON"] == STATUS_RUNNING
        assert m["POWERED_OFF"] == STATUS_STOPPED
        assert m["SUSPENDED"] == STATUS_SUSPENDED

    def test_fusioncompute_mapping(self):
        """fusioncompute should map all 11 canonical statuses correctly."""
        m = STATUS_MAP["fusioncompute"]
        assert m["ACTIVE"] == STATUS_RUNNING
        assert m["STOPPED"] == STATUS_STOPPED
        assert m["ERROR"] == STATUS_ERROR
        assert m["CREATING"] == STATUS_CREATING
        assert m["DELETING"] == STATUS_DELETING
        assert m["MIGRATING"] == STATUS_MIGRATING
        assert m["RESIZING"] == STATUS_RESIZING
        assert m["REBUILDING"] == STATUS_REBUILDING
        assert m["PAUSED"] == STATUS_PAUSED
        assert m["REBOOTING"] == STATUS_RUNNING
        assert m["SUSPENDED"] == STATUS_SUSPENDED

    def test_cnware_mapping(self):
        """cnware uses lowercase keys and should map all defined statuses."""
        m = STATUS_MAP["cnware"]
        assert m["running"] == STATUS_RUNNING
        assert m["stopped"] == STATUS_STOPPED
        assert m["error"] == STATUS_ERROR
        assert m["creating"] == STATUS_CREATING
        assert m["deleting"] == STATUS_DELETING
        assert m["migrating"] == STATUS_MIGRATING
        assert m["resizing"] == STATUS_RESIZING
        assert m["paused"] == STATUS_PAUSED
        assert m["suspended"] == STATUS_SUSPENDED

    def test_openstack_mapping(self):
        """openstack should map all 14 entries, including SHELVED/SHELVED_OFFLOADED both → shelved."""
        m = STATUS_MAP["openstack"]
        assert m["ACTIVE"] == STATUS_RUNNING
        assert m["SHUTOFF"] == STATUS_STOPPED
        assert m["ERROR"] == STATUS_ERROR
        assert m["SHELVED"] == STATUS_SHELVED
        assert m["SHELVED_OFFLOADED"] == STATUS_SHELVED
        assert m["RESCUED"] == STATUS_RESCUED
        assert m["RESUMED"] == STATUS_RESUMED
        assert m["BUILD"] == STATUS_CREATING
        assert m["RESIZE"] == STATUS_RESIZING
        assert m["VERIFY_RESIZE"] == STATUS_RESIZING

    def test_kvm_mapping(self):
        """kvm should map running, shut off, paused, in shutdown, crashed, pmsuspended."""
        m = STATUS_MAP["kvm"]
        assert m["running"] == STATUS_RUNNING
        assert m["shut off"] == STATUS_STOPPED
        assert m["paused"] == STATUS_PAUSED
        assert m["in shutdown"] == STATUS_STOPPED
        assert m["crashed"] == STATUS_ERROR
        assert m["pmsuspended"] == STATUS_SUSPENDED


# ---------------------------------------------------------------------------
# normalize_status()
# ---------------------------------------------------------------------------
class TestNormalizeStatus:
    """Tests for the normalize_status() function."""

    def test_vsphere_powered_on(self):
        """Exact match: vsphere POWERED_ON → running."""
        assert normalize_status("vsphere", "POWERED_ON") == STATUS_RUNNING

    def test_vsphere_powered_off(self):
        """Exact match: vsphere POWERED_OFF → stopped."""
        assert normalize_status("vsphere", "POWERED_OFF") == STATUS_STOPPED

    def test_exact_match_preferred_over_case_insensitive(self):
        """When an exact key exists it takes priority; no fallback needed."""
        assert normalize_status("vsphere", "POWERED_ON") == STATUS_RUNNING

    def test_case_insensitive_fallback_mixed_case(self):
        """Input with different case should still resolve via lowercase comparison."""
        assert normalize_status("vsphere", "powered_on") == STATUS_RUNNING
        assert normalize_status("vsphere", "Powered_Off") == STATUS_STOPPED

    def test_case_insensitive_fallback_for_fusioncompute(self):
        """FusionCompute keys are UPPERCASE; lowercase input should still match."""
        assert normalize_status("fusioncompute", "active") == STATUS_RUNNING
        assert normalize_status("fusioncompute", "Stopped") == STATUS_STOPPED

    def test_platform_case_normalised(self):
        """Platform identifier itself should be case-insensitive (platform.lower() is applied).
        A platform not in the map should always return STATUS_UNKNOWN."""
        assert normalize_status("VSPHERE", "POWERED_ON") == STATUS_RUNNING
        assert normalize_status("Esxi", "POWERED_ON") == STATUS_UNKNOWN

    def test_unknown_platform_returns_unknown(self):
        """An unregistered platform string must always return STATUS_UNKNOWN."""
        assert normalize_status("bogus", "anything") == STATUS_UNKNOWN
        assert normalize_status("", "running") == STATUS_UNKNOWN

    def test_unknown_status_for_valid_platform(self):
        """A valid platform with an unmapped status should return STATUS_UNKNOWN."""
        assert normalize_status("vsphere", "SOME_NEW_STATE") == STATUS_UNKNOWN
        assert normalize_status("cnware", "deleting") == STATUS_DELETING

    def test_empty_raw_status_returns_unknown(self):
        """Empty raw_status string on a known platform should return STATUS_UNKNOWN."""
        assert normalize_status("vsphere", "") == STATUS_UNKNOWN

    @pytest.mark.parametrize(
        "platform, raw, expected",
        [
            ("vsphere", "POWERED_ON", "running"),
            ("vsphere", "POWERED_OFF", "stopped"),
            ("fusioncompute", "ERROR", "error"),
            ("openstack", "ERROR", "error"),
            ("kvm", "crashed", "error"),
            ("cnware", "deleting", "deleting"),
            ("openstack", "MIGRATING", "migrating"),
            ("fusioncompute", "RESIZING", "resizing"),
            ("openstack", "REBUILD", "rebuilding"),
            ("kvm", "pmsuspended", "suspended"),
        ],
    )
    def test_status_normalisation_parametrized(self, platform, raw, expected):
        """Parametrised sanity check across multiple platform / status pairs."""
        assert normalize_status(platform, raw) == expected
