"""Platform API Client - HTTP bridge to Platform API Server.

Delegates real platform execution to the Platform API Server.
When the platform server is unreachable, falls back to local simulation.
"""
from __future__ import annotations

import asyncio
import httpx
import structlog

logger = structlog.get_logger(__name__)

PLATFORM_API_BASE = "http://localhost:8689/api/v1"

_platform_cache: dict[str, str] = {}


async def ensure_platform_registered(
    platform_type: str,
    name: str | None = None,
    host: str = "localhost",
    port: int = 0,
    username: str = "",
    password: str = "",
) -> str:
    cache_key = f"{platform_type}:{host}:{port}"
    if cache_key in _platform_cache:
        return _platform_cache[cache_key]
    try:
        async with httpx.AsyncClient(base_url=PLATFORM_API_BASE, timeout=1.0) as c:
            resp = await c.get("/platforms")
            if resp.status_code == 200:
                existing = resp.json()
                if isinstance(existing, list):
                    for p in existing:
                        if p.get("platform_type") == platform_type:
                            pid = p["id"]
                            _platform_cache[cache_key] = pid
                            return pid
            resp = await c.post("/platforms", json={
                "name": name or f"auto-{platform_type}",
                "platform_type": platform_type,
                "host": host,
                "port": port,
                "username": username,
                "password": password,
                "verify_ssl": False,
            })
            if resp.status_code == 201:
                pid = resp.json()["id"]
                _platform_cache[cache_key] = pid
                return pid
    except Exception as e:
        logger.warning("platform_register_failed", platform_type=platform_type, error=str(e))
    # Default: return last known vsphere platform ID
    for key, pid in list(_platform_cache.items()):
        if platform_type in key:
            return pid
    return ""


async def execute_via_platform_api(
    operation_id: str,
    params: dict,
) -> dict:
    platform_type = params.get("platform", "vsphere")
    host = params.get("host", "localhost")
    port = int(params.get("port", 0))
    platform_id = await ensure_platform_registered(platform_type, host=host, port=port)
    if not platform_id:
        return {"success": False, "error": "Platform API Server not available"}

    last_error = None
    for attempt in range(2):  # 2 attempts max
        try:
            async with httpx.AsyncClient(base_url=PLATFORM_API_BASE, timeout=15.0) as c:
                resp = await c.post("/operations", json={
                    "platform_id": platform_id,
                    "operation": operation_id,
                    "params": params,
                })
                if resp.status_code == 200:
                    return resp.json()
                return {"success": False, "error": f"Platform API: {resp.status_code}"}
        except httpx.ConnectError as e:
            last_error = f"Platform API Server unreachable: {e}"
            if attempt == 0:
                await asyncio.sleep(1)
                continue
        except httpx.TimeoutException as e:
            last_error = f"Platform API timeout: {e}"
            if attempt == 0:
                await asyncio.sleep(1)
                continue
        except Exception as e:
            return {"success": False, "error": str(e)}

    return {"success": False, "error": last_error}


async def list_platform_devices(platform_type: str = "vsphere") -> list[dict]:
    async with httpx.AsyncClient(base_url=PLATFORM_API_BASE, timeout=3.0) as c:
        try:
            resp = await c.get("/platforms")
            if resp.status_code == 200:
                for p in resp.json():
                    if p.get("platform_type") == platform_type:
                        dresp = await c.get(f"/platforms/{p['id']}/devices")
                        if dresp.status_code == 200:
                            return dresp.json().get("devices", [])
        except Exception:
            pass
    return []
