# -*- coding: utf-8 -*-
"""Scenario Registry -- Full SRE scenarios from Excel definition.
Generated from temp_sre.xlsx - 30 P0/P1 scenarios covering all categories.
"""
from __future__ import annotations
from app.orchestrator.engine import ScenarioWorkflow, ScenarioStep, ScenarioLevel, StepType

WORKFLOWS: dict[str, ScenarioWorkflow] = {}

# 虚拟机-在线迁移-宿主机之间 (计算虚拟化)

WORKFLOWS["vm_live_migrate"] = ScenarioWorkflow(
    id="vm_live_migrate",
    name="虚拟机-在线迁移-宿主机之间",
    category="计算虚拟化",
    level=ScenarioLevel.L2_SEMI_AUTO,
    priority="P0",
    frequency="16次/月",
    target_mttr="<20min",
    steps=[
        ScenarioStep(1, StepType.CHECK, "infra.ping", {"target": "%src_host%"}, "检测源宿主机连通性"),
        ScenarioStep(2, StepType.CHECK, "infra.ping", {"target": "%tgt_host%"}, "检测目标宿主机连通性"),
        ScenarioStep(3, StepType.CHECK, "infra.disk_usage", {"target": "%ds%"}, "检测存储挂载状态"),
        ScenarioStep(4, StepType.APPROVAL, description="审批迁移时机和目标主机", requires_approval=True),
        ScenarioStep(5, StepType.EXECUTE, "compute.vm_migrate", {"vm": "%vm_id%", "host": "%tgt_host%"}, "执行在线迁移"),
        ScenarioStep(6, StepType.VERIFY, "infra.ping", {"target": "%vm_ip%"}, "验证迁移后网络连通性"),
        ScenarioStep(7, StepType.NOTIFY, description="迁移完成通知"),
    ],
)

# 虚拟机-CPU/内存-在线扩容 (计算虚拟化)

WORKFLOWS["vm_resize"] = ScenarioWorkflow(
    id="vm_resize",
    name="虚拟机-CPU/内存-在线扩容",
    category="计算虚拟化",
    level=ScenarioLevel.L3_FULL_AUTO,
    priority="P0",
    frequency="6次/月",
    target_mttr="<8min",
    steps=[
        ScenarioStep(1, StepType.CHECK, "infra.ping", {"target": "%vm_ip%"}, "检测VM连通性"),
        ScenarioStep(2, StepType.CHECK, "infra.disk_usage", {"target": "%vm_ip%"}, "检测当前CPU/内存利用率"),
        ScenarioStep(3, StepType.EXECUTE, "compute.vm_resize", {"vm": "%vm_id%", "cpu": "%new_cpu%", "memory": "%new_mem%"}, "执行在线扩容"),
        ScenarioStep(4, StepType.VERIFY, "compute.vm_status", {"vm": "%vm_id%"}, "验证VM状态正常"),
        ScenarioStep(5, StepType.NOTIFY, description="扩容完成通知"),
    ],
)

# 虚拟机-在线迁移-存储之间 (计算虚拟化)

WORKFLOWS["vm_storage_migrate"] = ScenarioWorkflow(
    id="vm_storage_migrate",
    name="虚拟机-在线迁移-存储之间",
    category="计算虚拟化",
    level=ScenarioLevel.L1_NOTIFY,
    priority="P1",
    frequency="5次/月",
    target_mttr="N/A",
    steps=[
        ScenarioStep(1, StepType.CHECK, "infra.ping", {"target": "%src_host%"}, "检测源主机连通性"),
        ScenarioStep(2, StepType.APPROVAL, description="审批存储迁移方案", requires_approval=True),
        ScenarioStep(3, StepType.EXECUTE, "compute.vm_migrate_storage", {"vm": "%vm_id%", "datastore": "%tgt_ds%"}, "执行存储迁移"),
        ScenarioStep(4, StepType.VERIFY, "infra.ping", {"target": "%vm_ip%"}, "验证VM连通性"),
        ScenarioStep(5, StepType.NOTIFY, description="存储迁移通知"),
    ],
)

# 虚拟机-在线迁移-存储AZ之间 (计算虚拟化)

WORKFLOWS["vm_migrate_storage_az"] = ScenarioWorkflow(
    id="vm_migrate_storage_az",
    name="虚拟机-在线迁移-存储AZ之间",
    category="计算虚拟化",
    level=ScenarioLevel.L2_SEMI_AUTO,
    priority="P1",
    frequency="3次/月",
    target_mttr="<30min",
    steps=[
        ScenarioStep(1, StepType.CHECK, "infra.ping", {"target": "%src_host%"}, "检测源端连通性"),
        ScenarioStep(2, StepType.CHECK, "infra.disk_usage", {"target": "%tgt_ds%"}, "检测目标存储容量"),
        ScenarioStep(3, StepType.APPROVAL, description="审批跨AZ迁移", requires_approval=True),
        ScenarioStep(4, StepType.EXECUTE, "compute.vm_migrate_storage", {"vm": "%vm_id%", "datastore": "%tgt_ds%"}, "执行跨AZ存储迁移"),
        ScenarioStep(5, StepType.VERIFY, "infra.ping", {"target": "%vm_ip%"}, "验证VM连通性"),
        ScenarioStep(6, StepType.NOTIFY, description="跨AZ迁移完成通知"),
    ],
)

# 虚拟机-创建 (计算虚拟化)

WORKFLOWS["vm_create"] = ScenarioWorkflow(
    id="vm_create",
    name="虚拟机-创建",
    category="计算虚拟化",
    level=ScenarioLevel.L2_SEMI_AUTO,
    priority="P1",
    frequency="10次/月",
    target_mttr="<15min",
    steps=[
        ScenarioStep(1, StepType.APPROVAL, description="审批VM创建规格", requires_approval=True),
        ScenarioStep(2, StepType.CHECK, "infra.disk_usage", {"target": "%ds%"}, "检查存储和资源"),
        ScenarioStep(3, StepType.EXECUTE, "compute.vm_create", {"name": "%vm_name%", "cpuNum": "%cpu%", "memorySizeMB": "%mem%"}, "执行VM创建"),
        ScenarioStep(4, StepType.VERIFY, "infra.ping", {"target": "%vm_ip%"}, "验证VM连通性"),
        ScenarioStep(5, StepType.NOTIFY, description="VM创建通知"),
    ],
)

# 虚拟机-删除 (计算虚拟化)

WORKFLOWS["vm_delete"] = ScenarioWorkflow(
    id="vm_delete",
    name="虚拟机-删除",
    category="计算虚拟化",
    level=ScenarioLevel.L1_NOTIFY,
    priority="P2",
    frequency="3次/月",
    target_mttr="N/A",
    steps=[
        ScenarioStep(1, StepType.CHECK, "compute.vm_status", {"vm": "%vm_id%"}, "确认VM当前状态"),
        ScenarioStep(2, StepType.APPROVAL, description="审批VM删除", requires_approval=True),
        ScenarioStep(3, StepType.EXECUTE, "compute.vm_delete", {"vm": "%vm_id%"}, "执行VM删除"),
        ScenarioStep(4, StepType.VERIFY, "compute.vm_status", {"vm": "%vm_id%"}, "验证VM已删除"),
        ScenarioStep(5, StepType.NOTIFY, description="VM删除通知"),
    ],
)

# 本地磁盘/文件系统-扩容 (存储)

WORKFLOWS["disk_expand"] = ScenarioWorkflow(
    id="disk_expand",
    name="本地磁盘/文件系统-扩容",
    category="存储",
    level=ScenarioLevel.L3_FULL_AUTO,
    priority="P0",
    frequency="8次/月",
    target_mttr="<15min",
    steps=[
        ScenarioStep(1, StepType.CHECK, "infra.ping", {"target": "%target%"}, "检测主机连通性"),
        ScenarioStep(2, StepType.CHECK, "infra.disk_usage", {"target": "%target%"}, "检测当前磁盘使用率"),
        ScenarioStep(3, StepType.EXECUTE, "storage.disk_expand", {"target": "%target%", "disk": "%disk%", "new_size_gb": "%new_size_gb%"}, "执行磁盘扩容"),
        ScenarioStep(4, StepType.VERIFY, "infra.disk_usage", {"target": "%target%"}, "验证扩容结果"),
        ScenarioStep(5, StepType.NOTIFY, description="磁盘扩容通知"),
    ],
)

# NAS文件系统-新建NAS卷挂载 (存储)

WORKFLOWS["nas_mount"] = ScenarioWorkflow(
    id="nas_mount",
    name="NAS文件系统-新建NAS卷挂载",
    category="存储",
    level=ScenarioLevel.L2_SEMI_AUTO,
    priority="P1",
    frequency="5次/月",
    target_mttr="<30min",
    steps=[
        ScenarioStep(1, StepType.CHECK, "infra.ping", {"target": "%target%"}, "检测主机连通性"),
        ScenarioStep(2, StepType.EXECUTE, "storage.nas_mount", {"target": "%target%", "nas_path": "%nas_path%", "mount_point": "%mount_point%"}, "执行NAS挂载"),
        ScenarioStep(3, StepType.VERIFY, "infra.disk_usage", {"target": "%target%"}, "验证挂载结果"),
        ScenarioStep(4, StepType.APPROVAL, description="审批挂载配置", requires_approval=True),
        ScenarioStep(5, StepType.NOTIFY, description="NAS挂载通知"),
    ],
)

# NAS文件系统-卸载 (存储)

WORKFLOWS["nas_umount"] = ScenarioWorkflow(
    id="nas_umount",
    name="NAS文件系统-卸载",
    category="存储",
    level=ScenarioLevel.L2_SEMI_AUTO,
    priority="P2",
    frequency="2次/月",
    target_mttr="<15min",
    steps=[
        ScenarioStep(1, StepType.CHECK, "infra.ping", {"target": "%target%"}, "检测主机连通性"),
        ScenarioStep(2, StepType.CHECK, "infra.disk_usage", {"target": "%target%"}, "检查NAS使用状态"),
        ScenarioStep(3, StepType.APPROVAL, description="审批NAS卸载", requires_approval=True),
        ScenarioStep(4, StepType.EXECUTE, "storage.nas_umount", {"target": "%target%", "mount_point": "%mount_point%"}, "执行NAS卸载"),
        ScenarioStep(5, StepType.NOTIFY, description="NAS卸载通知"),
    ],
)

# 本地磁盘/文件系统-删除 (存储)

WORKFLOWS["disk_delete"] = ScenarioWorkflow(
    id="disk_delete",
    name="本地磁盘/文件系统-删除",
    category="存储",
    level=ScenarioLevel.L2_SEMI_AUTO,
    priority="P2",
    frequency="2次/月",
    target_mttr="<20min",
    steps=[
        ScenarioStep(1, StepType.CHECK, "infra.ping", {"target": "%target%"}, "检测主机连通性"),
        ScenarioStep(2, StepType.CHECK, "infra.disk_usage", {"target": "%target%"}, "检查磁盘状态"),
        ScenarioStep(3, StepType.APPROVAL, description="审批磁盘删除", requires_approval=True),
        ScenarioStep(4, StepType.EXECUTE, "storage.disk_delete", {"target": "%target%", "disk": "%disk%"}, "执行磁盘删除"),
        ScenarioStep(5, StepType.NOTIFY, description="磁盘删除通知"),
    ],
)

# 本地磁盘/文件系统-坏道修复 (存储)

WORKFLOWS["disk_repair"] = ScenarioWorkflow(
    id="disk_repair",
    name="本地磁盘/文件系统-坏道修复",
    category="存储",
    level=ScenarioLevel.L2_SEMI_AUTO,
    priority="P1",
    frequency="2次/月",
    target_mttr="<30min",
    steps=[
        ScenarioStep(1, StepType.CHECK, "infra.ping", {"target": "%target%"}, "检测主机连通性"),
        ScenarioStep(2, StepType.CHECK, "infra.disk_usage", {"target": "%target%"}, "检查磁盘坏道"),
        ScenarioStep(3, StepType.APPROVAL, description="审批修复方案", requires_approval=True),
        ScenarioStep(4, StepType.EXECUTE, "storage.disk_repair", {"target": "%target%", "disk": "%disk%"}, "执行磁盘修复"),
        ScenarioStep(5, StepType.NOTIFY, description="磁盘修复通知"),
    ],
)

# 操作系统-重启 (操作系统)

WORKFLOWS["os_reboot"] = ScenarioWorkflow(
    id="os_reboot",
    name="操作系统-重启",
    category="操作系统",
    level=ScenarioLevel.L3_FULL_AUTO,
    priority="P0",
    frequency="12次/月",
    target_mttr="<20min",
    steps=[
        ScenarioStep(1, StepType.CHECK, "infra.ping", {"target": "%target%"}, "检测重启前连通性"),
        ScenarioStep(2, StepType.CHECK, "infra.disk_usage", {"target": "%target%"}, "检查磁盘IOPS"),
        ScenarioStep(3, StepType.APPROVAL, description="审批重启时机", requires_approval=True),
        ScenarioStep(4, StepType.EXECUTE, "os.reboot", {"target": "%target%"}, "执行系统重启"),
        ScenarioStep(5, StepType.VERIFY, "infra.ping", {"target": "%target%"}, "验证重启后连通性"),
        ScenarioStep(6, StepType.NOTIFY, description="重启完成通知"),
    ],
)

# 操作系统补丁-安装 (操作系统)

WORKFLOWS["os_patch"] = ScenarioWorkflow(
    id="os_patch",
    name="操作系统补丁-安装",
    category="操作系统",
    level=ScenarioLevel.L2_SEMI_AUTO,
    priority="P0",
    frequency="4次/月",
    target_mttr="<60min",
    steps=[
        ScenarioStep(1, StepType.CHECK, "infra.ping", {"target": "%target%"}, "检测主机连通性"),
        ScenarioStep(2, StepType.CHECK, "infra.disk_usage", {"target": "%target%"}, "检查磁盘空间"),
        ScenarioStep(3, StepType.APPROVAL, description="审批补丁安装", requires_approval=True),
        ScenarioStep(4, StepType.EXECUTE, "os.patch_install", {"target": "%target%", "patches": "%patches%"}, "执行补丁安装"),
        ScenarioStep(5, StepType.VERIFY, "infra.service_check", {"target": "%target%", "service": "%service%"}, "验证服务正常"),
        ScenarioStep(6, StepType.NOTIFY, description="补丁安装通知"),
    ],
)

# Linux内核-参数更新 (操作系统)

WORKFLOWS["os_kernel_update"] = ScenarioWorkflow(
    id="os_kernel_update",
    name="Linux内核-参数更新",
    category="操作系统",
    level=ScenarioLevel.L2_SEMI_AUTO,
    priority="P1",
    frequency="2次/月",
    target_mttr="<30min",
    steps=[
        ScenarioStep(1, StepType.CHECK, "infra.ping", {"target": "%target%"}, "检测主机连通性"),
        ScenarioStep(2, StepType.CHECK, "infra.resource_check", {"target": "%target%"}, "检查当前内核参数"),
        ScenarioStep(3, StepType.APPROVAL, description="审批内核更新", requires_approval=True),
        ScenarioStep(4, StepType.EXECUTE, "os.kernel_param", {"target": "%target%", "params": "%params%"}, "更新内核参数"),
        ScenarioStep(5, StepType.NOTIFY, description="内核更新通知"),
    ],
)

# 操作系统-关机 (操作系统)

WORKFLOWS["os_shutdown"] = ScenarioWorkflow(
    id="os_shutdown",
    name="操作系统-关机",
    category="操作系统",
    level=ScenarioLevel.L3_FULL_AUTO,
    priority="P1",
    frequency="6次/月",
    target_mttr="<10min",
    steps=[
        ScenarioStep(1, StepType.CHECK, "infra.ping", {"target": "%target%"}, "检测关机前连通性"),
        ScenarioStep(2, StepType.CHECK, "infra.resource_check", {"target": "%target%"}, "检查运行中进程"),
        ScenarioStep(3, StepType.APPROVAL, description="审批关机", requires_approval=True),
        ScenarioStep(4, StepType.EXECUTE, "os.shutdown", {"target": "%target%"}, "执行关机"),
        ScenarioStep(5, StepType.VERIFY, "infra.ping_fail", {"target": "%target%"}, "确认已关机"),
    ],
)

# 应用服务-重启 (应用服务)

WORKFLOWS["service_restart"] = ScenarioWorkflow(
    id="service_restart",
    name="应用服务-重启",
    category="应用服务",
    level=ScenarioLevel.L2_SEMI_AUTO,
    priority="P0",
    frequency="8次/月",
    target_mttr="<10min",
    steps=[
        ScenarioStep(1, StepType.CHECK, "infra.ping", {"target": "%target%"}, "检测主机连通性"),
        ScenarioStep(2, StepType.CHECK, "infra.service_check", {"target": "%target%", "service": "%service%"}, "检测服务当前状态"),
        ScenarioStep(3, StepType.APPROVAL, description="审批服务重启", requires_approval=True),
        ScenarioStep(4, StepType.EXECUTE, "os.service_restart", {"target": "%target%", "service": "%service%"}, "执行服务重启"),
        ScenarioStep(5, StepType.VERIFY, "infra.service_check", {"target": "%target%", "service": "%service%"}, "验证服务已恢复"),
    ],
)

# 应用服务配置-重载 (应用服务)

WORKFLOWS["service_reload"] = ScenarioWorkflow(
    id="service_reload",
    name="应用服务配置-重载",
    category="应用服务",
    level=ScenarioLevel.L2_SEMI_AUTO,
    priority="P1",
    frequency="4次/月",
    target_mttr="<5min",
    steps=[
        ScenarioStep(1, StepType.CHECK, "infra.ping", {"target": "%target%"}, "检测主机连通性"),
        ScenarioStep(2, StepType.APPROVAL, description="审批配置重载", requires_approval=True),
        ScenarioStep(3, StepType.EXECUTE, "os.service_reload", {"target": "%target%", "service": "%service%"}, "执行配置重载"),
        ScenarioStep(4, StepType.NOTIFY, description="配置重载通知"),
    ],
)

# 应用服务-优雅停止 (应用服务)

WORKFLOWS["service_graceful_stop"] = ScenarioWorkflow(
    id="service_graceful_stop",
    name="应用服务-优雅停止",
    category="应用服务",
    level=ScenarioLevel.L2_SEMI_AUTO,
    priority="P1",
    frequency="4次/月",
    target_mttr="<15min",
    steps=[
        ScenarioStep(1, StepType.CHECK, "infra.ping", {"target": "%target%"}, "检测主机连通性"),
        ScenarioStep(2, StepType.CHECK, "infra.service_check", {"target": "%target%", "service": "%service%"}, "检测服务连接数"),
        ScenarioStep(3, StepType.APPROVAL, description="审批服务停止", requires_approval=True),
        ScenarioStep(4, StepType.EXECUTE, "os.service_stop", {"target": "%target%", "service": "%service%"}, "执行优雅停止"),
        ScenarioStep(5, StepType.NOTIFY, description="服务停止通知"),
    ],
)

# 应用服务-横向扩缩容 (应用服务)

WORKFLOWS["service_horizontal_scale"] = ScenarioWorkflow(
    id="service_horizontal_scale",
    name="应用服务-横向扩缩容",
    category="应用服务",
    level=ScenarioLevel.L2_SEMI_AUTO,
    priority="P1",
    frequency="3次/月",
    target_mttr="<30min",
    steps=[
        ScenarioStep(1, StepType.CHECK, "infra.ping", {"target": "%target%"}, "检测主机连通性"),
        ScenarioStep(2, StepType.CHECK, "infra.resource_check", {"target": "%target%"}, "检查集群资源"),
        ScenarioStep(3, StepType.APPROVAL, description="审批扩缩容方案", requires_approval=True),
        ScenarioStep(4, StepType.EXECUTE, "os.service_scale", {"target": "%target%", "service": "%service%", "replicas": "%replicas%"}, "执行扩缩容"),
        ScenarioStep(5, StepType.VERIFY, "infra.service_check", {"target": "%target%", "service": "%service%"}, "验证服务状态"),
    ],
)

# 操作系统用户-新建 (用户/权限)

WORKFLOWS["user_create"] = ScenarioWorkflow(
    id="user_create",
    name="操作系统用户-新建",
    category="用户/权限",
    level=ScenarioLevel.L3_FULL_AUTO,
    priority="P0",
    frequency="15次/月",
    target_mttr="<5min",
    steps=[
        ScenarioStep(1, StepType.APPROVAL, description="审批用户创建", requires_approval=True),
        ScenarioStep(2, StepType.EXECUTE, "os.user_create", {"target": "%target%", "username": "%username%", "groups": "%groups%"}, "执行用户创建"),
        ScenarioStep(3, StepType.VERIFY, "os.user_audit", {"target": "%target%"}, "验证用户已创建"),
        ScenarioStep(4, StepType.NOTIFY, description="用户创建通知"),
    ],
)

# 操作系统用户-删除 (用户/权限)

WORKFLOWS["user_delete"] = ScenarioWorkflow(
    id="user_delete",
    name="操作系统用户-删除",
    category="用户/权限",
    level=ScenarioLevel.L3_FULL_AUTO,
    priority="P1",
    frequency="5次/月",
    target_mttr="<5min",
    steps=[
        ScenarioStep(1, StepType.APPROVAL, description="审批用户删除", requires_approval=True),
        ScenarioStep(2, StepType.EXECUTE, "os.user_delete", {"target": "%target%", "username": "%username%"}, "执行用户删除"),
        ScenarioStep(3, StepType.VERIFY, "os.user_audit", {"target": "%target%"}, "验证用户已删除"),
        ScenarioStep(4, StepType.NOTIFY, description="用户删除通知"),
    ],
)

# SSH密钥-轮换 (用户/权限)

WORKFLOWS["ssh_key_update"] = ScenarioWorkflow(
    id="ssh_key_update",
    name="SSH密钥-轮换",
    category="用户/权限",
    level=ScenarioLevel.L3_FULL_AUTO,
    priority="P0",
    frequency="1次/季度",
    target_mttr="<30min",
    steps=[
        ScenarioStep(1, StepType.CHECK, "infra.ping", {"target": "%target%"}, "检测主机连通性"),
        ScenarioStep(2, StepType.APPROVAL, description="审批密钥轮换", requires_approval=True),
        ScenarioStep(3, StepType.EXECUTE, "os.ssh_key_rotate", {"target": "%target%", "user": "%user%"}, "执行密钥轮换"),
        ScenarioStep(4, StepType.NOTIFY, description="密钥轮换通知"),
    ],
)

# sudo权限-修改 (用户/权限)

WORKFLOWS["sudoers_update"] = ScenarioWorkflow(
    id="sudoers_update",
    name="sudo权限-修改",
    category="用户/权限",
    level=ScenarioLevel.L2_SEMI_AUTO,
    priority="P1",
    frequency="4次/月",
    target_mttr="<10min",
    steps=[
        ScenarioStep(1, StepType.CHECK, "infra.ping", {"target": "%target%"}, "检测主机连通性"),
        ScenarioStep(2, StepType.APPROVAL, description="审批sudo权限修改", requires_approval=True),
        ScenarioStep(3, StepType.EXECUTE, "os.sudoers_update", {"target": "%target%", "user": "%user%", "rules": "%rules%"}, "执行权限修改"),
        ScenarioStep(4, StepType.VERIFY, "os.user_audit", {"target": "%target%"}, "验证权限修改"),
        ScenarioStep(5, StepType.NOTIFY, description="权限修改通知"),
    ],
)

# SSL证书-到期自动续签 (证书/SSL)

WORKFLOWS["ssl_renew"] = ScenarioWorkflow(
    id="ssl_renew",
    name="SSL证书-到期自动续签",
    category="证书/SSL",
    level=ScenarioLevel.L3_FULL_AUTO,
    priority="P0",
    frequency="30次/月",
    target_mttr="<10min",
    steps=[
        ScenarioStep(1, StepType.CHECK, "infra.cert_check", {"hostname": "%host%", "port": "443"}, "检查证书到期时间"),
        ScenarioStep(2, StepType.EXECUTE, "security.ssl_renew", {"hostname": "%host%", "cert_type": "letsencrypt"}, "执行证书续签"),
        ScenarioStep(3, StepType.VERIFY, "infra.cert_check", {"hostname": "%host%", "port": "443"}, "验证证书已续签"),
        ScenarioStep(4, StepType.NOTIFY, description="证书续签通知"),
    ],
)

# DNS记录-修改 (网络)

WORKFLOWS["dns_update"] = ScenarioWorkflow(
    id="dns_update",
    name="DNS记录-修改",
    category="网络",
    level=ScenarioLevel.L3_FULL_AUTO,
    priority="P1",
    frequency="20次/月",
    target_mttr="<5min",
    steps=[
        ScenarioStep(1, StepType.CHECK, "infra.dns_resolve", {"domain": "%domain%"}, "检查当前DNS解析"),
        ScenarioStep(2, StepType.APPROVAL, description="审批DNS修改", requires_approval=True),
        ScenarioStep(3, StepType.EXECUTE, "network.dns_update", {"dns_server": "%dns_server%", "zone": "%zone%", "record": "%record%", "record_type": "%record_type%", "new_value": "%new_value%"}, "执行DNS修改"),
        ScenarioStep(4, StepType.NOTIFY, description="DNS修改通知"),
    ],
)

# IP地址-修改 (网络)

WORKFLOWS["ip_modify"] = ScenarioWorkflow(
    id="ip_modify",
    name="IP地址-修改",
    category="网络",
    level=ScenarioLevel.L2_SEMI_AUTO,
    priority="P1",
    frequency="5次/月",
    target_mttr="<15min",
    steps=[
        ScenarioStep(1, StepType.CHECK, "infra.ping", {"target": "%target%"}, "检测主机连通性"),
        ScenarioStep(2, StepType.CHECK, "infra.resource_check", {"target": "%target%"}, "检查当前网络配置"),
        ScenarioStep(3, StepType.APPROVAL, description="审批IP修改", requires_approval=True),
        ScenarioStep(4, StepType.EXECUTE, "network.ip_modify", {"target": "%target%", "ip": "%new_ip%", "netmask": "%netmask%", "gateway": "%gateway%"}, "执行IP修改"),
        ScenarioStep(5, StepType.NOTIFY, description="IP修改通知"),
    ],
)

# 数据库备份-验证 (数据库)

WORKFLOWS["db_backup_verify"] = ScenarioWorkflow(
    id="db_backup_verify",
    name="数据库备份-验证",
    category="数据库",
    level=ScenarioLevel.L2_SEMI_AUTO,
    priority="P0",
    frequency="30次/月",
    target_mttr="<30min",
    steps=[
        ScenarioStep(1, StepType.CHECK, "infra.ping", {"target": "%target%"}, "检测数据库连通性"),
        ScenarioStep(2, StepType.EXECUTE, "storage.backup_check", {"target": "%backup_id%"}, "检查备份状态"),
        ScenarioStep(3, StepType.EXECUTE, "storage.backup_restore_test", {"target": "%backup_id%"}, "执行恢复测试"),
        ScenarioStep(4, StepType.NOTIFY, description="备份验证通知"),
    ],
)

# Redis内存-自动扩容 (数据库)

WORKFLOWS["redis_resize"] = ScenarioWorkflow(
    id="redis_resize",
    name="Redis内存-自动扩容",
    category="数据库",
    level=ScenarioLevel.L3_FULL_AUTO,
    priority="P0",
    frequency="3次/月",
    target_mttr="<5min",
    steps=[
        ScenarioStep(1, StepType.CHECK, "infra.ping", {"target": "%target%"}, "检测Redis连通性"),
        ScenarioStep(2, StepType.CHECK, "infra.resource_check", {"target": "%target%"}, "检查当前内存使用"),
        ScenarioStep(3, StepType.APPROVAL, description="审批扩容方案", requires_approval=True),
        ScenarioStep(4, StepType.EXECUTE, "database.redis_resize", {"target": "%target%", "maxmemory": "%maxmemory%"}, "执行内存扩容"),
        ScenarioStep(5, StepType.NOTIFY, description="Redis扩容通知"),
    ],
)

# K8s Pod自动扩缩容-HPA调整 (容器/K8s)

WORKFLOWS["k8s_hpa"] = ScenarioWorkflow(
    id="k8s_hpa",
    name="K8s Pod自动扩缩容-HPA调整",
    category="容器/K8s",
    level=ScenarioLevel.L3_FULL_AUTO,
    priority="P0",
    frequency="10次/月",
    target_mttr="<3min",
    steps=[
        ScenarioStep(1, StepType.CHECK, "infra.ping", {"target": "%k8s_api%"}, "检测K8s API连通性"),
        ScenarioStep(2, StepType.CHECK, "infra.resource_check", {"target": "%namespace%"}, "检查命名空间资源"),
        ScenarioStep(3, StepType.EXECUTE, "k8s.hpa_update", {"target": "%k8s_api%", "deployment": "%deploy%", "min": "%min%", "max": "%max%", "cpu": "%cpu_threshold%"}, "执行HPA调整"),
        ScenarioStep(4, StepType.VERIFY, "k8s.pod_status", {"target": "%k8s_api%", "deployment": "%deploy%", "node": "%node%"}, "验证Pod状态"),
        ScenarioStep(5, StepType.NOTIFY, description="HPA调整通知"),
    ],
)

# K8s节点维护-Pod迁移 (容器/K8s)

WORKFLOWS["k8s_node_maintenance"] = ScenarioWorkflow(
    id="k8s_node_maintenance",
    name="K8s节点维护-Pod迁移",
    category="容器/K8s",
    level=ScenarioLevel.L2_SEMI_AUTO,
    priority="P1",
    frequency="2次/月",
    target_mttr="<30min",
    steps=[
        ScenarioStep(1, StepType.CHECK, "infra.ping", {"target": "%k8s_api%"}, "检测K8s API连通性"),
        ScenarioStep(2, StepType.CHECK, "infra.resource_check", {"target": "%k8s_api%"}, "检查集群资源"),
        ScenarioStep(3, StepType.APPROVAL, description="审批节点维护", requires_approval=True),
        ScenarioStep(4, StepType.EXECUTE, "k8s.pod_evict", {"target": "%k8s_api%", "node": "%node%"}, "驱逐Pod"),
        ScenarioStep(5, StepType.EXECUTE, "k8s.node_drain", {"target": "%k8s_api%", "node": "%node%"}, "排空节点"),
        ScenarioStep(6, StepType.VERIFY, "k8s.pod_status", {"target": "%k8s_api%", "node": "%node%"}, "验证Pod已迁移"),
        ScenarioStep(7, StepType.NOTIFY, description="节点维护通知"),
    ],
)

# 告警自动分类-根因推荐 (巡检/告警)

WORKFLOWS["alert_triage"] = ScenarioWorkflow(
    id="alert_triage",
    name="告警自动分类-根因推荐",
    category="巡检/告警",
    level=ScenarioLevel.L3_FULL_AUTO,
    priority="P0",
    frequency="100次/月",
    target_mttr="<3min",
    steps=[
        ScenarioStep(1, StepType.CHECK, "infra.alert_query", {"alert_id": "%alert_id%"}, "查询告警详情"),
        ScenarioStep(2, StepType.EXECUTE, "analysis.root_cause", {"alert_id": "%alert_id%"}, "执行根因分析"),
        ScenarioStep(3, StepType.EXECUTE, "remediation.ticket_create", {"alert_id": "%alert_id%", "recommendation": "%recommend%"}, "创建修复工单"),
        ScenarioStep(4, StepType.NOTIFY, description="告警分析通知"),
    ],
)

# 每日巡检-自动化执行 (巡检/告警)

WORKFLOWS["daily_inspection"] = ScenarioWorkflow(
    id="daily_inspection",
    name="每日巡检-自动化执行",
    category="巡检/告警",
    level=ScenarioLevel.L3_FULL_AUTO,
    priority="P0",
    frequency="30次/月",
    target_mttr="<30min",
    steps=[
        ScenarioStep(1, StepType.EXECUTE, "inspection.run", {"scope": "%scope%"}, "执行巡检"),
        ScenarioStep(2, StepType.EXECUTE, "analysis.health_score", {"inspection_id": "%inspection_id%"}, "计算健康分"),
        ScenarioStep(3, StepType.EXECUTE, "remediation.auto_fix", {"inspection_id": "%inspection_id%"}, "自动修复可修复项"),
        ScenarioStep(4, StepType.NOTIFY, description="巡检报告通知"),
    ],
)

# 漏洞扫描-自动修复 (安全合规)

# 用户权限-审计 (安全合规)

WORKFLOWS["permission_audit"] = ScenarioWorkflow(
    id="permission_audit",
    name="用户权限-审计",
    category="安全合规",
    level=ScenarioLevel.L2_SEMI_AUTO,
    priority="P1",
    frequency="1次/月",
    target_mttr="<60min",
    steps=[
        ScenarioStep(1, StepType.EXECUTE, "os.user_audit", {"target": "%host%"}, "执行用户权限审计"),
        ScenarioStep(2, StepType.EXECUTE, "analysis.audit_report", {"host": "%host%", "audit_data": "%audit_data%"}, "生成审计报告"),
        ScenarioStep(3, StepType.APPROVAL, description="审批用户权限修复", requires_approval=True),
        ScenarioStep(4, StepType.EXECUTE, "os.user_fix", {"host": "%host%", "fixes": "%fixes%"}, "执行权限修复"),
        ScenarioStep(5, StepType.NOTIFY, description="权限审计通知"),
    ],
)

# 备份验证-完整流程 (备份容灾)

WORKFLOWS["backup_verification"] = ScenarioWorkflow(
    id="backup_verification",
    name="备份验证-完整流程",
    category="备份容灾",
    level=ScenarioLevel.L3_FULL_AUTO,
    priority="P0",
    frequency="30次/月",
    target_mttr="<30min",
    steps=[
        ScenarioStep(1, StepType.EXECUTE, "storage.backup_check", {"target": "%backup_id%"}, "检查备份状态"),
        ScenarioStep(2, StepType.EXECUTE, "storage.backup_restore_test", {"target": "%backup_id%"}, "执行恢复测试"),
        ScenarioStep(3, StepType.VERIFY, "infra.service_check", {"target": "%restore_host%", "service": "%service%"}, "验证恢复结果"),
        ScenarioStep(4, StepType.NOTIFY, description="备份验证通知"),
    ],
)

# ============================================================
# 中间件巡检 (21 workflows)
# ============================================================

# 中间件巡检 (???)

# ??? (???)

# NAS中间件巡检 (???)

# NAS中间件巡检 (???)

# 中间件巡检?? (???)

# 中间件巡检 (???)

# 审计完成通知 (???)

# 中间件巡检/日常巡检 (日常巡检)

# 中间件巡检 (日常巡检)

# swap?? (日常巡检)

# 中间件巡检?? (日常巡检)

# 中间件巡检?? (日常巡检)

# 日常巡检 (日常巡检)

# 中间件巡检? (日常巡检)

# 日常巡检 (日常巡检)

# 日常巡检 (日常巡检)

# 中间件巡检? (???)

# 中间件巡检?? (???)

# MySQL日常巡检 (日常巡检)

# Redis中间件巡检 (日常巡检)

# SSL中间件巡检 (日常巡检)

