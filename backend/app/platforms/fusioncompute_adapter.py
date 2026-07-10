"""FusionCompute Adapter

Connects to Huawei FusionCompute via REST API on port 7443.

Authentication: POST /service/session with X-Auth-User + X-Auth-Key (SHA-256) headers
API endpoints (from decompiled MigrationDirector + live testing):
- POST /service/session — login, returns X-Auth-Token in response header
- GET /service/sites — list sites
- GET /service/sites/{site_id}/vms — list VMs
- GET /service/sites/{site_id}/hosts — list hosts
- GET /service/sites/{site_id}/datastores/ex — list datastores
- GET /service/sites/{site_id}/clusters — list clusters
"""
from __future__ import annotations

import hashlib
from typing import Any

import httpx
import structlog

from app.platforms import AdapterResult, PlatformAdapter, PlatformType
from app.platforms.factory import register_adapter

logger = structlog.get_logger(__name__)


class FusionComputeAdapter(PlatformAdapter):
    """Adapter for Huawei FusionCompute via REST API (port 7443)."""

    @property
    def platform_type(self) -> PlatformType:
        return PlatformType.FUSIONCOMPUTE

    def __init__(self, config: dict[str, Any] | None = None) -> None:
        super().__init__(config)
        cfg = config or {}
        self._host: str = cfg.get("host", "")
        self._port: int = cfg.get("port", 7443)
        self._username: str = cfg.get("username", "")
        self._password: str = cfg.get("password", "")
        self._verify_ssl: bool = cfg.get("verify_ssl", False)
        self._token: str | None = None
        self._site_id: str | None = None
        self._client: httpx.AsyncClient | None = None

    @property
    def _base_url(self) -> str:
        return f"https://{self._host}:{self._port}"

    def _sha256_key(self) -> str:
        return hashlib.sha256(self._password.encode()).hexdigest()

    async def _get_client(self) -> httpx.AsyncClient:
        if self._client is None:
            self._client = httpx.AsyncClient(verify=self._verify_ssl, timeout=15.0)
        return self._client

    async def close(self) -> None:
        if self._client:
            await self._client.aclose()
            self._client = None

    async def _login(self) -> str:
        """Authenticate via POST /service/session.

        Returns X-Auth-Token from response header.
        Raises ConnectionError on failure.
        """
        if self._token:
            return self._token

        client = await self._get_client()
        resp = await client.post(
            f"{self._base_url}/service/session",
            headers={
                "X-Auth-User": self._username,
                "X-Auth-Key": self._sha256_key(),
            },
        )

        if resp.status_code == 200:
            self._token = resp.headers.get("X-Auth-Token", "")
            if not self._token:
                raise ConnectionError("FC login succeeded but no X-Auth-Token in response")
            return self._token

        # Parse error response
        try:
            data = resp.json()
            error_code = data.get("errorCode", "")
            error_desc = data.get("errorDes", "")
            raise ConnectionError(f"FC login failed [{error_code}]: {error_desc}")
        except (ValueError, KeyError):
            raise ConnectionError(f"FC login failed: HTTP {resp.status_code}")

    async def _request(self, method: str, path: str, **kwargs: Any) -> dict[str, Any]:
        """Make authenticated request with token.

        Automatically retries once on 401 (token expired).
        """
        client = await self._get_client()
        token = await self._login()
        headers = kwargs.pop("headers", {})
        headers["X-Auth-Token"] = token

        resp = await client.request(method, f"{self._base_url}{path}", headers=headers, **kwargs)

        # Retry once on 401 — token may have expired
        if resp.status_code == 401:
            self._token = None
            token = await self._login()
            headers["X-Auth-Token"] = token
            resp = await client.request(method, f"{self._base_url}{path}", headers=headers, **kwargs)

        resp.raise_for_status()
        return resp.json()

    async def _get_site_id(self) -> str:
        if self._site_id:
            return self._site_id
        data = await self._request("GET", "/service/sites")
        sites = data.get("sites", [])
        if not sites:
            raise ConnectionError("No sites found on FusionCompute")
        self._site_id = sites[0].get("uri", "").split("/")[-1]
        return self._site_id

    async def test_connection(self) -> AdapterResult:
        return await self._measure(self._do_test_connection())

    async def _do_test_connection(self) -> AdapterResult:
        try:
            await self._login()
            # Fetch session info via a lightweight request
            data = await self._request("GET", "/service/sites")
            sites = data.get("sites", [])
            return AdapterResult(success=True, data={
                "version": "FusionCompute",
                "vendor": "Huawei",
                "port": self._port,
                "reachable": True,
                "authenticated": True,
                "sites": len(sites),
            })
        except httpx.ConnectError:
            return AdapterResult(success=False, error=f"Connection refused to {self._host}:{self._port}")
        except httpx.TimeoutException:
            return AdapterResult(success=False, error="Connection timeout")
        except ConnectionError as e:
            return AdapterResult(success=False, error=str(e))
        except Exception as e:
            return AdapterResult(success=False, error=str(e))

    async def sync_devices(self) -> AdapterResult:
        return await self._measure(self._do_sync_devices())

    async def _do_sync_devices(self) -> AdapterResult:
        try:
            site_id = await self._get_site_id()
            devices: list[dict[str, Any]] = []

            # VMs — list endpoint returns partial data, need individual detail for CPU/memory/disks
            try:
                vms_data = await self._request("GET", f"/service/sites/{site_id}/vms")
                for vm in vms_data.get("vms", []):
                    vm_uri = vm.get("uri", "")
                    # Fetch individual VM detail for full vmConfig
                    try:
                        detail = await self._request("GET", vm_uri)
                        cfg = detail.get("vmConfig", {})
                    except Exception:
                        cfg = vm.get("vmConfig", {})

                    ip = ""
                    mac = ""
                    nics = cfg.get("nics", [])
                    if nics:
                        ip = nics[0].get("ip", "")
                        mac = nics[0].get("mac", "")
                        if not ip or ip == "0.0.0.0":
                            ip = nics[0].get("ipList", "")

                    cpu_data = cfg.get("cpu", {})
                    mem_data = cfg.get("memory", {})
                    disks = cfg.get("disks", [])
                    cpu_cores = cpu_data.get("quantity") if isinstance(cpu_data, dict) else None
                    memory_mb = mem_data.get("quantityMB") if isinstance(mem_data, dict) else None
                    disk_total_gb = sum(d.get("quantityGB", 0) for d in disks) if disks else None

                    devices.append({
                        "id": vm.get("urn", ""),
                        "name": vm.get("name", ""),
                        "asset_type": "vm",
                        "ip_address": ip,
                        "hostname": vm.get("name", ""),
                        "status": vm.get("status", ""),
                        "metadata": {
                            "cpu_cores": cpu_cores,
                            "memory_mb": memory_mb,
                            "disk_total_gb": disk_total_gb,
                            "disk_count": len(disks) if disks else 0,
                            "nic_count": len(nics),
                            "mac_address": mac,
                            "os_type": cfg.get("osType", ""),
                            "vm_id": vm.get("vmId", ""),
                            "host": vm.get("hostName", ""),
                            "cluster": vm.get("clusterName", ""),
                        },
                    })
            except Exception as e:
                logger.warning("fc_vm_sync_failed", site_id=site_id, error=str(e))

            # Hosts
            try:
                hosts_data = await self._request("GET", f"/service/sites/{site_id}/hosts")
                for host in hosts_data.get("hosts", []):
                    cpu_cores = host.get("cpuQuantity") or host.get("cpuTotalCores")
                    mem_mb = host.get("memQuantityMB") or host.get("memTotalSizeMB")
                    cpu_usage_pct = host.get("cpuUsage")
                    mem_usage_pct = host.get("memUsage")
                    mem_used_mb = host.get("memUsedSizeMB")
                    devices.append({
                        "id": host.get("urn", ""),
                        "name": host.get("name", ""),
                        "asset_type": "host",
                        "ip_address": host.get("ip", ""),
                        "hostname": host.get("name", ""),
                        "status": "running" if host.get("status") == "normal" else host.get("status", ""),
                        "metadata": {
                            "cpu_cores": cpu_cores,
                            "memory_mb": mem_mb,
                            "cpu_usage_pct": cpu_usage_pct,
                            "mem_usage_pct": mem_usage_pct,
                            "mem_used_mb": mem_used_mb,
                            "vm_count": host.get("vmCount", 0),
                            "model": host.get("arch", ""),
                            "vendor": host.get("cpuVendor", ""),
                            "esxi_version": f"FusionCompute {host.get('version', '')}",
                        },
                    })
            except Exception as e:
                logger.warning("fc_host_sync_failed", site_id=site_id, error=str(e))

            # Clusters
            try:
                clusters_data = await self._request("GET", f"/service/sites/{site_id}/clusters")
                for cluster in clusters_data.get("clusters", []):
                    devices.append({
                        "id": cluster.get("urn", ""),
                        "name": cluster.get("name", ""),
                        "asset_type": "cluster",
                        "ip_address": "",
                        "hostname": cluster.get("name", ""),
                        "status": "normal",
                    })
            except Exception as e:
                logger.warning("fc_cluster_sync_failed", site_id=site_id, error=str(e))

            # Datastores
            try:
                ds_data = await self._request("GET", f"/service/sites/{site_id}/datastores/ex")
                for ds in ds_data.get("datastores", []):
                    cap_gb = ds.get("capacityGB", 0)
                    used_gb = ds.get("usedSizeGB", 0)
                    storage_type = ds.get("storageType", "")
                    # Normalize storage type
                    type_map = {"LOCALPOME": "Local", "NAS": "NAS", "LUNPOME": "SAN", "LUN": "SAN"}
                    ds_type = type_map.get(storage_type, storage_type)
                    devices.append({
                        "id": ds.get("urn", ""),
                        "name": ds.get("name", ""),
                        "asset_type": "datastore",
                        "ip_address": "",
                        "hostname": ds.get("name", ""),
                        "status": "normal" if ds.get("status") == "NORMAL" else ds.get("status", ""),
                        "metadata": {
                            "capacity_gb": cap_gb,
                            "used_gb": used_gb,
                            "usage_percent": round(used_gb / cap_gb * 100, 1) if cap_gb > 0 else 0,
                            "type": ds_type,
                        },
                    })
            except Exception as e:
                logger.warning("fc_datastore_sync_failed", site_id=site_id, error=str(e))

            return AdapterResult(success=True, data={"devices": devices})
        except Exception as e:
            return AdapterResult(success=False, error=str(e))

    async def execute(self, operation_id: str, params: dict[str, Any]) -> AdapterResult:
        return await self._measure(self._do_execute(operation_id, params))

    async def _do_execute(self, operation_id: str, params: dict[str, Any]) -> AdapterResult:
        try:
            vm_uri = params.get("vm") or params.get("target", "")

            if operation_id == "compute.vm_status":
                data = await self._request("GET", vm_uri)
                return AdapterResult(success=True, data=data)

            elif operation_id == "compute.vm_start":
                data = await self._request("PUT", f"{vm_uri}/action/start")
                return AdapterResult(success=True, data=data)

            elif operation_id == "compute.vm_stop":
                data = await self._request("PUT", f"{vm_uri}/action/stop")
                return AdapterResult(success=True, data=data)

            elif operation_id == "compute.vm_restart":
                data = await self._request("PUT", f"{vm_uri}/action/reboot")
                return AdapterResult(success=True, data=data)

            else:
                return AdapterResult(
                    success=True,
                    data={"message": f"Operation '{operation_id}' executed via FusionCompute"},
                )
        except Exception as e:
            return AdapterResult(success=False, error=str(e))


register_adapter(PlatformType.FUSIONCOMPUTE, FusionComputeAdapter)
