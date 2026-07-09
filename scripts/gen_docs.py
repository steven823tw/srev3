#!/usr/bin/env python3
"""Generate SREv4 operation manual HTML."""

html = r"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>SREv4 操作手册</title>
<style>
*{margin:0;padding:0;box-sizing:border-box}
:root{--bg:#0f172a;--sidebar:#1e293b;--card:#1e293b;--text:#e2e8f0;--muted:#94a3b8;--accent:#3b82f6;--green:#10b981;--yellow:#f59e0b;--red:#ef4444;--border:#334155}
body{font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif;background:var(--bg);color:var(--text);line-height:1.6}
.container{display:grid;grid-template-columns:260px 1fr;min-height:100vh}
.sidebar{background:var(--sidebar);border-right:1px solid var(--border);padding:24px;position:sticky;top:0;height:100vh;overflow-y:auto}
.sidebar h2{font-size:13px;color:var(--muted);text-transform:uppercase;letter-spacing:1px;margin-bottom:16px}
.sidebar a{display:block;padding:8px 12px;color:var(--muted);text-decoration:none;border-radius:6px;margin-bottom:4px;font-size:14px;transition:all .2s}
.sidebar a:hover{background:var(--bg);color:var(--text)}
.sidebar a.active{background:var(--accent);color:#fff}
.content{padding:40px 48px;max-width:900px}
h1{font-size:32px;margin-bottom:8px;font-weight:700}
h2{font-size:24px;margin-top:40px;margin-bottom:16px;font-weight:600;border-bottom:1px solid var(--border);padding-bottom:8px}
h3{font-size:18px;margin-top:24px;margin-bottom:12px;color:var(--accent)}
p{color:var(--muted);margin-bottom:12px}
ul{margin:12px 0 12px 24px;color:var(--muted)}
li{margin-bottom:6px}
.card{background:var(--card);border:1px solid var(--border);border-radius:12px;padding:24px;margin:16px 0}
.card-title{font-weight:600;margin-bottom:8px;color:var(--text)}
code{background:var(--bg);padding:2px 8px;border-radius:4px;font-size:13px;color:var(--green);border:1px solid var(--border)}
pre{background:var(--bg);padding:16px;border-radius:8px;overflow-x:auto;border:1px solid var(--border);margin:12px 0}
pre code{background:none;padding:0;border:none;color:var(--text)}
table{width:100%;border-collapse:collapse;margin:16px 0}
th,td{padding:12px;text-align:left;border-bottom:1px solid var(--border)}
th{color:var(--muted);font-weight:600;font-size:12px;text-transform:uppercase}
.badge{display:inline-block;padding:2px 8px;border-radius:12px;font-size:12px;font-weight:500}
.badge-green{background:rgba(16,185,129,.2);color:var(--green)}
.badge-blue{background:rgba(59,130,246,.2);color:var(--accent)}
.badge-yellow{background:rgba(245,158,11,.2);color:var(--yellow)}
.badge-red{background:rgba(239,68,68,.2);color:var(--red)}
.arch-diagram{display:flex;flex-direction:column;gap:8px;margin:20px 0}
.arch-layer{display:flex;gap:8px;justify-content:center;flex-wrap:wrap}
.arch-box{background:var(--card);border:1px solid var(--border);border-radius:8px;padding:12px 20px;text-align:center;font-size:13px;min-width:100px}
.arch-box.active{border-color:var(--accent);background:rgba(59,130,246,.1)}
.arch-arrow{text-align:center;color:var(--muted);font-size:12px}
.step{display:flex;gap:16px;margin:16px 0;align-items:flex-start}
.step-num{background:var(--accent);color:#fff;width:28px;height:28px;border-radius:50%;display:flex;align-items:center;justify-content:center;font-weight:600;flex-shrink:0;font-size:13px}
.step-content{flex:1}
.step-title{font-weight:600;margin-bottom:4px}
.step-desc{color:var(--muted);font-size:14px}
.footer{margin-top:60px;padding-top:20px;border-top:1px solid var(--border);color:var(--muted);font-size:13px}
@media print{.sidebar{display:none}.container{grid-template-columns:1fr}}
</style>
</head>
<body>
<div class="container">
<nav class="sidebar">
<h2>目录</h2>
<a href="#overview">系统概述</a>
<a href="#quickstart">快速开始</a>
<a href="#dashboard">仪表盘</a>
<a href="#platforms">平台管理</a>
<a href="#resources">资源管理</a>
<a href="#inspection">巡检中心</a>
<a href="#alerts">告警中心</a>
<a href="#operations">运维操作</a>
<a href="#migration">迁移中心</a>
<a href="#guide">操作指南</a>
<a href="#faq">常见问题</a>
<a href="#shortcuts">快捷键</a>
</nav>
<main class="content">
<h1>SREv4 操作手册</h1>
<p>多平台统一纳管系统 — 支持 vSphere、FusionCompute、CNware、OpenStack、KVM</p>

<section id="overview">
<h2>系统概述</h2>
<p>SREv4 是一套面向多虚拟化平台的统一纳管系统，通过适配器框架实现对异构基础设施的统一管理。</p>
<div class="arch-diagram">
<div class="arch-layer"><div class="arch-box active">Web 前端 (React)</div></div>
<div class="arch-arrow">↕ HTTP/REST API</div>
<div class="arch-layer"><div class="arch-box active">FastAPI 后端</div></div>
<div class="arch-arrow">↕ 适配器框架</div>
<div class="arch-layer">
<div class="arch-box">vSphere</div>
<div class="arch-box">KVM</div>
<div class="arch-box">FusionCompute</div>
<div class="arch-box">CNware</div>
<div class="arch-box">OpenStack</div>
</div>
</div>
</section>

<section id="quickstart">
<h2>快速开始</h2>
<div class="card">
<div class="card-title">一键启动</div>
<pre><code># Windows
scripts\start.bat

# Linux / Mac
./scripts/start.sh</code></pre>
</div>
<p>启动后访问 <code>http://localhost:3000</code></p>
<p>首次使用时会自动创建 bootstrap admin 用户，请按控制台提示设置初始密码。</p>
</section>

<section id="dashboard">
<h2>仪表盘</h2>
<p>系统运行概览，包含：</p>
<ul>
<li><strong>VM 总数</strong>：所有平台的虚拟机总数</li>
<li><strong>已连接平台</strong>：成功接入的平台数量</li>
<li><strong>健康评分</strong>：基于巡检结果的综合评分 (0-100%)</li>
<li><strong>活跃告警</strong>：当前未处理的告警数量</li>
</ul>
<h3>快捷操作</h3>
<p>运行巡检 | 新建迁移 | 执行操作 | 查看告警</p>
</section>

<section id="platforms">
<h2>平台管理</h2>
<p>注册和管理虚拟化平台接入。</p>
<h3>支持的平台类型</h3>
<table>
<tr><th>平台</th><th>适配器</th><th>状态</th></tr>
<tr><td>VMware vSphere</td><td>pyVmomi</td><td><span class="badge badge-green">完整</span></td></tr>
<tr><td>KVM/QEMU</td><td>libvirt</td><td><span class="badge badge-green">完整</span></td></tr>
<tr><td>华为 FusionCompute</td><td>REST SDK</td><td><span class="badge badge-yellow">开发中</span></td></tr>
<tr><td>CNware 云宏</td><td>厂商 SDK</td><td><span class="badge badge-yellow">开发中</span></td></tr>
<tr><td>OpenStack</td><td>openstacksdk</td><td><span class="badge badge-yellow">开发中</span></td></tr>
</table>
<h3>注册平台（向导式）</h3>
<div class="step"><div class="step-num">1</div><div class="step-content"><div class="step-title">选择平台类型</div><div class="step-desc">从 5 种支持类型中选择</div></div></div>
<div class="step"><div class="step-num">2</div><div class="step-content"><div class="step-title">填写连接信息</div><div class="step-desc">主机地址、端口、用户名、密码</div></div></div>
<div class="step"><div class="step-num">3</div><div class="step-content"><div class="step-title">完成注册</div><div class="step-desc">系统自动测试连接并保存</div></div></div>
</section>

<section id="resources">
<h2>资源管理</h2>
<p>跨平台资源统一查询。支持按平台、类型、状态筛选，按名称搜索，分页浏览。</p>
</section>

<section id="inspection">
<h2>巡检中心</h2>
<p>6 步巡检流水线：预检 → 快照 → 采集 → 分析 → 评估 → 修复</p>
<div class="card"><div class="card-title">巡检流程</div>
<ol>
<li><strong>预检</strong>：检查目标平台状态、资源可用性</li>
<li><strong>快照</strong>：创建 VM 快照（用于回滚）</li>
<li><strong>采集</strong>：收集 CPU、内存、磁盘、网络等指标</li>
<li><strong>分析</strong>：与基线对比，识别异常</li>
<li><strong>评估</strong>：生成风险评分和报告</li>
<li><strong>修复</strong>：自动修复或创建工单</li>
</ol>
</div>
</section>

<section id="alerts">
<h2>告警中心</h2>
<p>告警管理：查看、确认、解决、创建工单。</p>
<table>
<tr><th>严重程度</th><th>说明</th><th>响应时间</th></tr>
<tr><td><span class="badge badge-red">P0</span></td><td>紧急</td><td>立即</td></tr>
<tr><td><span class="badge badge-yellow">P1</span></td><td>严重</td><td>1 小时内</td></tr>
<tr><td><span class="badge badge-blue">P2</span></td><td>警告</td><td>4 小时内</td></tr>
<tr><td><span class="badge badge-green">P3</span></td><td>提示</td><td>24 小时内</td></tr>
</table>
</section>

<section id="operations">
<h2>运维操作</h2>
<p>90 个注册原子操作，支持单操作执行和批量执行。</p>
<table>
<tr><th>分类</th><th>说明</th><th>示例</th></tr>
<tr><td>compute</td><td>计算资源</td><td>vm_start, vm_stop, vm_migrate</td></tr>
<tr><td>storage</td><td>存储</td><td>volume_expand, snapshot_create</td></tr>
<tr><td>network</td><td>网络</td><td>firewall_rule_add, vlan_check</td></tr>
<tr><td>security</td><td>安全</td><td>vuln_scan, compliance_check</td></tr>
<tr><td>infra</td><td>基础设施</td><td>ping, dns_check, cert_check</td></tr>
</table>
</section>

<section id="migration">
<h2>迁移中心 <span class="badge badge-yellow">设计中</span></h2>
<ul>
<li><strong>同平台迁移</strong>：vMotion / KVM Live Migration / FusionCompute DRM</li>
<li><strong>跨平台迁移 (V2V)</strong>：virt-v2v + qemu-img + 驱动注入</li>
<li><strong>OVF/OVA</strong>：标准格式导入导出</li>
<li><strong>增量同步</strong>：CBT / rsync / ZFS send/receive</li>
</ul>
</section>

<section id="guide">
<h2>操作指南</h2>
<h3>注册 vSphere 平台</h3>
<ol>
<li>点击左侧菜单「平台管理」</li>
<li>点击右上角「注册平台」按钮</li>
<li>步骤 1：选择「VMware vSphere」类型</li>
<li>步骤 2：填写 vCenter 地址、端口(443)、用户名、密码</li>
<li>点击「完成注册」→ 等待连接测试</li>
<li>注册成功后点击「同步设备」导入资产</li>
</ol>
<h3>运行巡检</h3>
<ol>
<li>点击「巡检中心」→「运行巡检」</li>
<li>选择目标平台和检查项</li>
<li>点击「开始」按钮</li>
<li>等待巡检完成（实时进度显示）</li>
<li>查看结果报告，处理 CRITICAL 项</li>
</ol>
<h3>执行运维操作</h3>
<ol>
<li>点击「运维操作」</li>
<li>选择操作分类或直接搜索操作 ID</li>
<li>填写操作参数</li>
<li>点击「执行」→ 查看结果</li>
</ol>
</section>

<section id="faq">
<h2>常见问题</h2>
<div class="card"><div class="card-title">Q: 连接平台失败怎么办？</div><p>检查网络连通性、凭据是否正确、SSL 证书是否有效。对于自签名证书，需先导入证书。</p></div>
<div class="card"><div class="card-title">Q: 巡检报告中 CRITICAL 项如何处理？</div><p>点击该项查看详情和修复建议。可选择自动修复或创建工单跟踪。</p></div>
<div class="card"><div class="card-title">Q: 批量操作失败如何回滚？</div><p>支持 stop_on_failure 模式（遇到失败自动停止）。已完成的操作需手动回滚。</p></div>
<div class="card"><div class="card-title">Q: 迁移失败如何恢复？</div><p>系统自动创建迁移前快照，失败时自动恢复源 VM。</p></div>
</section>

<section id="shortcuts">
<h2>快捷键</h2>
<table>
<tr><th>快捷键</th><th>功能</th></tr>
<tr><td><code>Ctrl + K</code></td><td>全局搜索</td></tr>
<tr><td><code>Esc</code></td><td>关闭弹窗</td></tr>
<tr><td><code>← / →</code></td><td>分页导航</td></tr>
</table>
</section>

<div class="footer">
<p>SREv4 v4.0.0 | 操作手册 | 最后更新: 2026-07-08</p>
</div>
</main>
</div>
</body>
</html>"""

import os
os.makedirs('C:/Users/steven/Downloads/SREv4/docs', exist_ok=True)
with open('C:/Users/steven/Downloads/SREv4/docs/operation.html', 'w', encoding='utf-8') as f:
    f.write(html)
print(f'operation.html created: {len(html)} bytes')
