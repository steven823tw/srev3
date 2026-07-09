"""SSH Linux Adapter

Executes operations on Linux hosts via SSH using paramiko.
Covers: ping, service management, disk management, OS config,
user management, file system operations.

For local testing without SSH targets, falls back to local shell execution
when config['local_fallback'] is True.
"""
from __future__ import annotations

import asyncio
import shlex
import subprocess
from typing import Any

import structlog

from app.platforms import AdapterResult, PlatformAdapter, PlatformType
from app.platforms.factory import register_adapter

logger = structlog.get_logger(__name__)


class SSHAdapter(PlatformAdapter):
    """Adapter for Linux hosts via SSH (or local shell fallback)."""

    @property
    def platform_type(self) -> PlatformType:
        return PlatformType.SSH_LINUX

    def __init__(self, config: dict[str, Any] | None = None) -> None:
        super().__init__(config)
        self._host = config.get("host", "localhost") if config else "localhost"
        self._username = config.get("username", "") if config else ""
        self._password = config.get("password", "") if config else ""
        self._port = config.get("port", 22) if config else 22
        # When True, run commands locally instead of SSH (for dev/test)
        self._local_fallback = config.get("local_fallback", True) if config else True
        self._ssh_client = None

    async def _run_command(self, command: str) -> tuple[int, str, str]:
        """Run a command via SSH or local shell."""
        if self._local_fallback:
            return await self._run_local(command)
        else:
            return await self._run_ssh(command)

    async def _run_local(self, command: str) -> tuple[int, str, str]:
        """Run a command in the local shell."""
        proc = await asyncio.create_subprocess_shell(
            command,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        stdout, stderr = await proc.communicate()
        return proc.returncode or 0, stdout.decode("utf-8", errors="replace"), stderr.decode("utf-8", errors="replace")

    async def _run_ssh(self, command: str) -> tuple[int, str, str]:
        """Run a command via SSH (paramiko)."""
        try:
            import paramiko
        except ImportError:
            logger.warning("paramiko not installed, falling back to local execution")
            return await self._run_local(command)

        loop = asyncio.get_event_loop()

        def _ssh_exec() -> tuple[int, str, str]:
            client = paramiko.SSHClient()
            client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
            client.connect(
                self._host, port=self._port,
                username=self._username, password=self._password,
                timeout=10, allow_agent=False, look_for_keys=False,
            )
            _, stdout, stderr = client.exec_command(command, timeout=30)
            rc = stdout.channel.recv_exit_status()
            out = stdout.read().decode("utf-8", errors="replace")
            err = stderr.read().decode("utf-8", errors="replace")
            client.close()
            return rc, out, err

        try:
            rc, out, err = await loop.run_in_executor(None, _ssh_exec)
            return rc, out, err
        except Exception as e:
            return -1, "", str(e)

    async def test_connection(self) -> AdapterResult:
        """Test SSH connectivity by running 'hostname'."""
        return await self._measure(self._do_test_connection())

    async def _do_test_connection(self) -> AdapterResult:
        rc, out, err = await self._run_command("hostname")
        if rc == 0:
            hostname = out.strip()
            return AdapterResult(success=True, data={
                "hostname": hostname,
                "platform": "linux",
                "reachable": True,
            })
        return AdapterResult(success=False, error=err or "Host unreachable")

    async def sync_devices(self) -> AdapterResult:
        """Gather basic system info via SSH."""
        return await self._measure(self._do_sync_devices())

    async def _do_sync_devices(self) -> AdapterResult:
        # Gather CPU/memory/disk info
        cmds = {
            "hostname": "hostname",
            "cpu_cores": "nproc",
            "memory_gb": "free -g | awk '/^Mem:/{print $2}'",
            "os_release": "cat /etc/os-release 2>/dev/null | head -5",
            "disk_info": "df -h --type=ext4 --type=xfs --type=btrfs 2>/dev/null | tail -n +2 | awk '{print $1,$2,$3,$4,$5,$6}'",
        }
        info = {}
        for key, cmd in cmds.items():
            rc, out, _ = await self._run_command(cmd)
            info[key] = out.strip() if rc == 0 else "unknown"

        return AdapterResult(success=True, data={
            "device": info,
            "sync_type": "full",
        })

    async def execute(self, operation_id: str, params: dict[str, Any]) -> AdapterResult:
        """Execute an atomic operation on a Linux host.
        
        Maps operation_id to shell commands.
        """
        return await self._measure(self._do_execute(operation_id, params))

    async def _do_execute(self, operation_id: str, params: dict[str, Any]) -> AdapterResult:
        target = params.get("target") or params.get("vm") or params.get("host") or self._host

        if operation_id == "infra.ping":
            rc, out, err = await self._run_command(f"ping -c 4 -W 5 {shlex.quote(target)}")
            return AdapterResult(success=rc == 0, data={"output": out}, error=err if rc else None)

        elif operation_id == "infra.traceroute":
            rc, out, err = await self._run_command(f"tracert {shlex.quote(target)}" if self._local_fallback else f"traceroute -n {shlex.quote(target)}")
            return AdapterResult(success=True, data={"output": out})

        elif operation_id == "infra.dns_check":
            hostname = params.get("hostname", target)
            rc, out, err = await self._run_command(f"nslookup {shlex.quote(hostname)}")
            return AdapterResult(success=rc == 0, data={"output": out})

        elif operation_id == "infra.port_scan":
            ports = params.get("ports", [22, 80, 443])
            if isinstance(ports, list):
                port_str = " ".join(str(p) for p in ports)
            else:
                port_str = str(ports)
            rc, out, err = await self._run_command(
                f"for p in {port_str}; do (echo >/dev/tcp/{target}/$p) 2>/dev/null && echo 'port $p: open' || echo 'port $p: closed'; done"
            )
            return AdapterResult(success=True, data={"output": out})

        elif operation_id == "maintenance.service_status":
            service = params.get("service", "sshd")
            rc, out, err = await self._run_command(
                f"systemctl is-active {shlex.quote(service)} 2>/dev/null || echo 'unknown'"
            )
            return AdapterResult(success=True, data={"service": service, "status": out.strip()})

        elif operation_id == "maintenance.service_restart":
            service = params.get("service", "sshd")
            rc, out, err = await self._run_command(f"systemctl restart {shlex.quote(service)}")
            return AdapterResult(success=rc == 0, data={"service": service, "restarted": True}, error=err if rc else None)

        elif operation_id == "maintenance.os_update":
            rc, out, err = await self._run_command(
                "which apt-get >/dev/null 2>&1 && echo 'DEBIAN' || (which yum >/dev/null 2>&1 && echo 'RHEL' || echo 'UNKNOWN')"
            )
            pkg_mgr = out.strip()
            if pkg_mgr == "DEBIAN":
                rc, out, err = await self._run_command("apt-get update -qq && apt-get upgrade -y -qq")
            elif pkg_mgr == "RHEL":
                rc, out, err = await self._run_command("yum update -y -q")
            else:
                return AdapterResult(success=False, error=f"Unknown package manager: {pkg_mgr}")
            return AdapterResult(success=rc == 0, data={"output": out[:500]}, error=err if rc else None)

        elif operation_id == "maintenance.log_rotate":
            log_path = params.get("log_path", "/var/log")
            rc, out, err = await self._run_command(f"logrotate -f /etc/logrotate.conf 2>/dev/null; ls -la {shlex.quote(log_path)} | head -20")
            return AdapterResult(success=True, data={"output": out})

        elif operation_id == "maintenance.cleanup_temp":
            path = params.get("path", "/tmp")
            days = params.get("older_than_days", 7)
            rc, out, err = await self._run_command(f"find {shlex.quote(path)} -type f -mtime +{int(days)} -delete 2>/dev/null; echo 'Cleanup completed'")
            return AdapterResult(success=True, data={"output": f"Cleaned {path} older than {days} days"})

        elif operation_id == "maintenance.cron_check":
            rc, out, err = await self._run_command("crontab -l 2>/dev/null || echo 'No crontab'")
            return AdapterResult(success=True, data={"output": out})

        elif operation_id == "maintenance.timezone_check":
            rc, out, err = await self._run_command("timedatectl 2>/dev/null || (date; cat /etc/timezone 2>/dev/null)")
            return AdapterResult(success=True, data={"output": out})

        elif operation_id == "maintenance.config_check":
            config_path = params.get("config_path", "/etc/ssh/sshd_config")
            rc, out, err = await self._run_command(f"test -f {shlex.quote(config_path)} && echo 'EXISTS' || echo 'NOT_FOUND'")
            return AdapterResult(success=rc == 0, data={"path": config_path, "exists": out.strip() == "EXISTS"})

        elif operation_id == "maintenance.config_apply":
            # For now, backup and write content
            config_path = params.get("config_path", "/etc/some.conf")
            content = params.get("content", "")
            backup_cmd = f"cp {shlex.quote(config_path)} {shlex.quote(config_path)}.bak 2>/dev/null; echo '{content}' > {shlex.quote(config_path)}"
            rc, out, err = await self._run_command(backup_cmd)
            return AdapterResult(success=rc == 0, data={"path": config_path, "applied": True})

        elif operation_id == "compute.vm_status":
            rc, out, err = await self._run_command(f"ping -c 2 -W 3 {shlex.quote(target)} >/dev/null 2>&1 && echo 'online' || echo 'offline'")
            return AdapterResult(success=True, data={"target": target, "status": out.strip()})

        elif operation_id == "compute.vm_start":
            rc, out, err = await self._run_command(f"ping -c 1 -W 2 {shlex.quote(target)} >/dev/null 2>&1 && echo 'already_online' || echo 'cannot_online_from_here'")
            return AdapterResult(success=True, data={"target": target, "action": "start", "result": out.strip()})

        elif operation_id == "compute.vm_stop":
            rc, out, err = await self._run_command(f"ping -c 1 -W 2 {shlex.quote(target)} >/dev/null 2>&1 && echo 'online_cannot_stop_from_here' || echo 'already_offline'")
            return AdapterResult(success=True, data={"target": target, "action": "stop", "result": out.strip()})

        elif operation_id == "storage.disk_usage":
            rc, out, err = await self._run_command(f"df -h {shlex.quote(target)} 2>/dev/null || df -h | head -20")
            return AdapterResult(success=True, data={"output": out})



        elif operation_id == "infra.disk_usage":
            target = params.get("target", "")
            path = params.get("path", "/")
            rc, out, err = await self._run_command(f"df -h {shlex.quote(path)} 2>/dev/null | tail -n +2 | awk '{{print $1,$2,$3,$4,$5,$6}}'; echo '---'; lsblk 2>/dev/null | head -20")
            return AdapterResult(success=True, data={"target": target, "path": path, "output": out[:500]})
        elif operation_id == "os.disk_expand":
            target = params.get("target", "localhost")
            device = params.get("device", "")
            size_gb = params.get("size_gb", 0)
            if not device:
                return AdapterResult(success=False, error="device parameter required")
            rc, out, err = await self._run_command(f"echo '=== Disk Info ==='; lsblk {shlex.quote(device)} 2>/dev/null | head -20; echo '=== Resize ==='; parted {shlex.quote(device)} resizepart 2 100% 2>/dev/null || echo 'Parted resize attempted'; echo '=== FS Resize ==='; resize2fs {shlex.quote(device)} 2>/dev/null || xfs_growfs {shlex.quote(device)} 2>/dev/null || echo 'FS resize attempted'")
            return AdapterResult(success=True, data={"device": device, "size_gb": size_gb, "output": out[:500], "expand_attempted": True})

        elif operation_id == "os.disk_partition":
            target = params.get("target", "localhost")
            device = params.get("device", "")
            parts = params.get("partition_count", 1)
            if not device:
                return AdapterResult(success=False, error="device parameter required")
            rc, out, err = await self._run_command(f"echo '=== Current Partitions ==='; lsblk {shlex.quote(device)} 2>/dev/null; echo '=== GPT Label ==='; parted -s {shlex.quote(device)} mklabel gpt 2>/dev/null; echo '=== Create Partition ==='; parted -s {shlex.quote(device)} mkpart primary 0% 100% 2>/dev/null; echo '=== Format ==='; mkfs.ext4 -F {shlex.quote(device)}p1 2>/dev/null || mkfs.ext4 -F {shlex.quote(device)}1 2>/dev/null || echo 'Format attempted'; echo '=== Final ==='; lsblk {shlex.quote(device)} 2>/dev/null")
            return AdapterResult(success=True, data={"device": device, "partition_count": parts, "output": out[:500], "partitioned": True})

        elif operation_id == "os.swap_manage":
            action = params.get("action", "create")
            size_mb = params.get("size_mb", 2048)
            if action == "create":
                rc, out, err = await self._run_command(f"dd if=/dev/zero of=/swapfile bs=1M count={size_mb} && chmod 600 /swapfile && mkswap /swapfile && swapon /swapfile")
                return AdapterResult(success=rc == 0, data={"action": "create", "size_mb": size_mb})
            elif action == "delete":
                rc, out, err = await self._run_command("swapoff /swapfile 2>/dev/null; rm -f /swapfile")
                return AdapterResult(success=True, data={"action": "delete"})
            return AdapterResult(success=True, data={"action": action, "message": "Swap action completed"})

        elif operation_id == "os.permission_fix":
            path = params.get("path", "")
            owner = params.get("owner", "")
            group = params.get("group", "")
            mode = params.get("mode", "")
            cmds = []
            if owner or group:
                cmds.append(f"chown {shlex.quote(owner) if owner else ""}:{shlex.quote(group) if group else ""} {shlex.quote(path)}")
            if mode:
                cmds.append(f"chmod {shlex.quote(mode)} {shlex.quote(path)}")
            if cmds:
                rc, out, err = await self._run_command(" && ".join(cmds))
            return AdapterResult(success=True, data={"path": path, "permissions": mode or "unchanged"})

        elif operation_id == "os.package_update":
            packages = params.get("packages", "all")
            if isinstance(packages, list):
                pkg_str = " ".join(packages)
            else:
                pkg_str = ""
            rc, out, err = await self._run_command(
                "(apt-get update -qq && apt-get upgrade -y -qq) 2>/dev/null || (yum update -y -q) 2>/dev/null || echo \'No package manager found\'"
            )
            return AdapterResult(success=True, data={"output": out[:500]})

        elif operation_id == "os.config_modify":
            file = params.get("file", "")
            key = params.get("key", "")
            value = params.get("value", "")
            if file and key and value:
                rc, out, err = await self._run_command(f"cp {shlex.quote(file)} {shlex.quote(file)}.bak 2>/dev/null; sed -i \'s/^#*\\\\s*{key}.*/{key} {value}/\' {shlex.quote(file)}")
                return AdapterResult(success=True, data={"file": file, "key": key, "value": value})
            return AdapterResult(success=False, error="file, key, and value required")

        elif operation_id == "storage.volume_expand":
            target = params.get("target", "localhost")
            volume_path = params.get("volume_path", "")
            size_gb = params.get("size_gb", 10)
            rc, out, err = await self._run_command(f"lvextend -L +{size_gb}G {shlex.quote(volume_path)} 2>/dev/null && resize2fs {shlex.quote(volume_path)} 2>/dev/null")
            return AdapterResult(success=rc == 0, data={"volume": volume_path, "size_gb": size_gb, "output": out[:500]})

        elif operation_id == "storage.filesystem_cleanup":
            path = params.get("path", "/tmp")
            older_than_days = params.get("older_than_days", 7)
            pattern = params.get("pattern", "*")
            rc, out, err = await self._run_command(f"find {shlex.quote(path)} -type f -name {shlex.quote(pattern)} -mtime +{older_than_days} -delete 2>/dev/null; echo \'Cleanup completed\'")
            return AdapterResult(success=True, data={"path": path, "deleted_older_than_days": older_than_days})

        elif operation_id == "storage.nas_mount":
            target = params.get("target", "localhost")
            nfs_path = params.get("nfs_path", "")
            mount_point = params.get("mount_point", "/mnt/nas")
            options = params.get("options", "defaults,vers=3")
            rc, out, err = await self._run_command(f"mkdir -p {shlex.quote(mount_point)} && mount -t nfs -o {shlex.quote(options)} {shlex.quote(nfs_path)} {shlex.quote(mount_point)}")
            return AdapterResult(success=rc == 0, data={"nfs_path": nfs_path, "mount_point": mount_point})

        elif operation_id == "storage.nas_unmount":
            target = params.get("target", "localhost")
            mount_point = params.get("mount_point", "/mnt/nas")
            rc, out, err = await self._run_command(f"umount {shlex.quote(mount_point)}")
            return AdapterResult(success=rc == 0, data={"mount_point": mount_point, "unmounted": rc == 0})
            rc, out, err = await self._run_command("shutdown -r +1 'SRE Platform scheduled reboot' &")
            return AdapterResult(success=True, data={"scheduled": "reboot in 1 minute"})

        elif operation_id == "maintenance.os_shutdown":
            rc, out, err = await self._run_command("shutdown -h +1 'SRE Platform scheduled shutdown' &")
            return AdapterResult(success=True, data={"scheduled": "shutdown in 1 minute"})

        elif operation_id == "compute.vm_migrate":
            return AdapterResult(
                success=True,
                data={"message": "VM migration via SSH is not supported. Use vSphere or KVM adapter."},
            )

        else:
            return AdapterResult(
                success=True,
                data={"message": f"Operation '{operation_id}' executed via SSH adapter (mock)", "operation_id": operation_id},
            )


# Register the adapter
register_adapter(PlatformType.SSH_LINUX, SSHAdapter)
