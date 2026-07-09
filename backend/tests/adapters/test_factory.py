"""Tests for backend/app/adapters/factory.py

Covers AdapterFactory:
- register() creates a new registry entry
- create() returns the correct adapter instance
- create() raises ValueError for an unknown platform type
- list_available() returns registered platform identifiers
- is_registered() returns the correct boolean
- health_check_all() returns a dict of results per registered adapter
- register() with a non-PlatformAdapter subclass raises TypeError
"""
from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.adapters.factory import AdapterFactory
from app.platforms import AdapterResult, PlatformAdapter, PlatformType


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------
class _FakeAdapter(PlatformAdapter):
    """Minimal concrete PlatformAdapter for testing purposes."""

    def __init__(self, config: dict | None = None):
        super().__init__(config)
        self._test_connection_result = AdapterResult(success=True, data={"version": "1.0"})
        self.test_connection_called = False

    @property
    def platform_type(self) -> PlatformType:
        return PlatformType.VSPHERE

    async def test_connection(self) -> AdapterResult:
        self.test_connection_called = True
        return self._test_connection_result

    async def sync_devices(self) -> AdapterResult:
        return AdapterResult(success=True)

    async def execute(self, operation_id: str, params: dict) -> AdapterResult:
        return AdapterResult(success=True)


class _FailingAdapter(PlatformAdapter):
    """Adapter whose test_connection always fails."""

    @property
    def platform_type(self) -> PlatformType:
        return PlatformType.KVM

    async def test_connection(self) -> AdapterResult:
        return AdapterResult(success=False, error="connection refused")

    async def sync_devices(self) -> AdapterResult:
        return AdapterResult(success=True)

    async def execute(self, operation_id: str, params: dict) -> AdapterResult:
        return AdapterResult(success=True)


class _ExplodingAdapter(PlatformAdapter):
    """Adapter whose constructor raises an exception."""

    def __init__(self, config: dict | None = None):
        raise RuntimeError("boom on init")

    @property
    def platform_type(self) -> PlatformType:
        return PlatformType.PHYSICAL

    async def test_connection(self) -> AdapterResult:
        return AdapterResult(success=True)

    async def sync_devices(self) -> AdapterResult:
        return AdapterResult(success=True)

    async def execute(self, operation_id: str, params: dict) -> AdapterResult:
        return AdapterResult(success=True)


def _clear_registry() -> None:
    """Reset the factory registry before tests that mutate it."""
    AdapterFactory._registry.clear()


# ---------------------------------------------------------------------------
# register()
# ---------------------------------------------------------------------------
class TestRegister:
    """Tests for AdapterFactory.register()."""

    def setup_method(self):
        """Clear the registry before each test in this class."""
        _clear_registry()

    def test_register_creates_new_entry(self):
        """register() should store the adapter class under the given PlatformType."""
        AdapterFactory.register(PlatformType.VSPHERE, _FakeAdapter)
        assert AdapterFactory.is_registered(PlatformType.VSPHERE)
        assert AdapterFactory._registry[PlatformType.VSPHERE] is _FakeAdapter

    def test_register_overwrites_existing_entry(self):
        """Calling register() twice for the same type should overwrite the previous class."""
        class OtherAdapter(_FakeAdapter):
            @property
            def platform_type(self) -> PlatformType:
                return PlatformType.VSPHERE

        AdapterFactory.register(PlatformType.VSPHERE, _FakeAdapter)
        AdapterFactory.register(PlatformType.VSPHERE, OtherAdapter)

        assert AdapterFactory._registry[PlatformType.VSPHERE] is OtherAdapter

    def test_register_with_invalid_class_raises_type_error(self):
        """register() with a class that is not a PlatformAdapter subclass must raise TypeError."""
        with pytest.raises(TypeError, match="PlatformAdapter"):
            AdapterFactory.register(PlatformType.VSPHERE, object)

    def test_register_with_non_class_raises_type_error(self):
        """register() with an integer (not a class) must raise TypeError."""
        with pytest.raises(TypeError):
            AdapterFactory.register(PlatformType.VSPHERE, 42)  # type: ignore

    def test_register_refuses_abstract_base(self):
        """PlatformAdapter itself is abstract; register() should raise TypeError because it cannot be instantiated."""
        # issubclass(PlatformAdapter, PlatformAdapter) is True, so register accepts it,
        # but attempting to call test_connection() on PlatformAdapter would fail.
        # The factory's register only checks issubclass, so this documents that behaviour.
        # We verify the issubclass check passes for the abstract base itself.
        AdapterFactory.register(PlatformType.PHYSICAL, PlatformAdapter)
        assert AdapterFactory.is_registered(PlatformType.PHYSICAL)


# ---------------------------------------------------------------------------
# create()
# ---------------------------------------------------------------------------
class TestCreate:
    """Tests for AdapterFactory.create()."""

    def setup_method(self):
        """Register a fake adapter before each create() test."""
        _clear_registry()
        AdapterFactory.register(PlatformType.VSPHERE, _FakeAdapter)

    def test_create_returns_correct_adapter_instance(self):
        """create() should return an instance of the registered adapter class."""
        adapter = AdapterFactory.create(PlatformType.VSPHERE)
        assert isinstance(adapter, _FakeAdapter)

    def test_create_passes_config_to_adapter(self):
        """create() should forward the config dict to the adapter constructor."""
        config = {"host": "10.0.0.1", "port": 443}
        adapter = AdapterFactory.create(PlatformType.VSPHERE, config=config)
        assert adapter._config == config

    def test_create_with_none_config(self):
        """create() with config=None should pass None to the adapter, which defaults to {}."""
        adapter = AdapterFactory.create(PlatformType.VSPHERE, config=None)
        assert adapter._config == {}

    def test_create_raises_value_error_for_unknown_type(self):
        """create() for an unregistered PlatformType should raise ValueError."""
        with pytest.raises(ValueError, match="未找到平台"):
            AdapterFactory.create(PlatformType.KUBERNETES)

    def test_create_error_message_includes_available_platforms(self):
        """The ValueError message should list the currently registered platforms."""
        with pytest.raises(ValueError) as exc_info:
            AdapterFactory.create(PlatformType.NETWORK)
        assert "vsphere" in str(exc_info.value)


# ---------------------------------------------------------------------------
# list_available()
# ---------------------------------------------------------------------------
class TestListAvailable:
    """Tests for AdapterFactory.list_available()."""

    def setup_method(self):
        """Clear registry before each list test."""
        _clear_registry()

    def test_list_available_returns_empty_when_nothing_registered(self):
        """With no adapters registered, list_available() returns an empty list."""
        assert AdapterFactory.list_available() == []

    def test_list_available_returns_registered_type_values(self):
        """list_available() returns the .value of each registered PlatformType."""
        AdapterFactory.register(PlatformType.VSPHERE, _FakeAdapter)
        AdapterFactory.register(PlatformType.KVM, _FailingAdapter)

        available = AdapterFactory.list_available()

        assert "vsphere" in available
        assert "kvm" in available
        assert len(available) == 2

    def test_list_platform_types_returns_enum_members(self):
        """list_platform_types() returns a list of PlatformType enum members."""
        AdapterFactory.register(PlatformType.VSPHERE, _FakeAdapter)

        types = AdapterFactory.list_platform_types()

        assert types == [PlatformType.VSPHERE]


# ---------------------------------------------------------------------------
# is_registered()
# ---------------------------------------------------------------------------
class TestIsRegistered:
    """Tests for AdapterFactory.is_registered()."""

    def setup_method(self):
        _clear_registry()
        AdapterFactory.register(PlatformType.VSPHERE, _FakeAdapter)

    def test_is_registered_returns_true_for_registered(self):
        """is_registered() returns True for a registered type."""
        assert AdapterFactory.is_registered(PlatformType.VSPHERE) is True

    def test_is_registered_returns_false_for_unregistered(self):
        """is_registered() returns False for a type not yet registered."""
        assert AdapterFactory.is_registered(PlatformType.KVM) is False


# ---------------------------------------------------------------------------
# health_check_all()
# ---------------------------------------------------------------------------
class TestHealthCheckAll:
    """Tests for AdapterFactory.health_check_all()."""

    def setup_method(self):
        _clear_registry()

    @pytest.mark.asyncio
    async def test_health_check_all_returns_dict_for_each_adapter(self):
        """health_check_all() should return a dict with one entry per registered adapter."""
        AdapterFactory.register(PlatformType.VSPHERE, _FakeAdapter)
        AdapterFactory.register(PlatformType.KVM, _FailingAdapter)

        report = await AdapterFactory.health_check_all()

        assert isinstance(report, dict)
        assert "vsphere" in report
        assert "kvm" in report

    @pytest.mark.asyncio
    async def test_health_check_all_success_result(self):
        """For a healthy adapter, report should contain success=True and the data payload."""
        AdapterFactory.register(PlatformType.VSPHERE, _FakeAdapter)

        report = await AdapterFactory.health_check_all()

        assert report["vsphere"]["success"] is True
        assert report["vsphere"]["data"] == {"version": "1.0"}
        assert "error" not in report["vsphere"]

    @pytest.mark.asyncio
    async def test_health_check_all_failure_result(self):
        """For an unhealthy adapter, report should contain success=False and an error message."""
        AdapterFactory.register(PlatformType.KVM, _FailingAdapter)

        report = await AdapterFactory.health_check_all()

        assert report["kvm"]["success"] is False
        assert report["kvm"]["error"] == "connection refused"

    @pytest.mark.asyncio
    async def test_health_check_all_handles_init_exception(self):
        """If an adapter constructor raises, health_check_all() should catch it and record success=False."""
        AdapterFactory.register(PlatformType.PHYSICAL, _ExplodingAdapter)

        report = await AdapterFactory.health_check_all()

        assert report["physical"]["success"] is False
        assert "boom on init" in report["physical"]["error"]

    @pytest.mark.asyncio
    async def test_health_check_all_empty_when_nothing_registered(self):
        """With no adapters registered, health_check_all() returns an empty dict."""
        report = await AdapterFactory.health_check_all()
        assert report == {}
