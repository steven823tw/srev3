#!/usr/bin/env python3
"""Generate SREv4 admin manual HTML."""

html = r"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>SREv4 管理手册</title>
<style>
*{margin:0;padding:0;box-sizing:border-box}
:root{--bg:#0f172a;--sidebar:#1e293b;--card:#1e293b;--text:#e2e8f0;--muted:#94a3b8;--accent:#3b82f6;--green:#10b981;--yellow:#f59e0b;--red:#ef4444;--border:#334155}
body{font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif;background:var(--bg);color:var(--text);line-height:1.6}
.container{display:grid;grid-template-columns:260px 1fr;min-height:100vh}
.sidebar{background:var(--sidebar);border-right:1px solid var(--border);padding:24px;position:sticky;top:0;height:100vh;overflow-y:auto}
.sidebar h2{font-size:13px;color:var(--muted);text-transform:uppercase;letter-spacing:1px;margin-bottom:16px}
.sidebar a{display:block;padding:8px 12px;color:var(--muted);text-decoration:none;border-radius:6px;margin-bottom:4px;font-size:14px}
.sidebar a:hover{background:var(--bg);color:var(--text)}
.content{padding:40px 48px;max-width:900px}
h1{font-size:32px;margin-bottom:8px;font-weight:700}
h2{font-size:24px;margin-top:40px;margin-bottom:16px;font-weight:600;border-bottom:1px solid var(--border);padding-bottom:8px}
h3{font-size:18px;margin-top:24px;margin-bottom:12px;color:var(--accent)}
p{color:var(--muted);margin-bottom:12px}
ul,ol{margin:12px 0 12px 24px;color:var(--muted)}
li{margin-bottom:6px}
.card{background:var(--card);border:1px solid var(--border);border-radius:12px;padding:24px;margin:16px 0}
.card-title{font-weight:600;margin-bottom:8px;color:var(--text)}
.code-block{background:var(--bg);border:1px solid var(--border);border-radius:8px;margin:12px 0;overflow:hidden}
.code-header{background:var(--card);padding:8px 16px;font-size:12px;color:var(--muted);border-bottom:1px solid var(--border)}
pre{padding:16px;overflow-x:auto;margin:0}
code{font-family:"JetBrains Mono","Fira Code",monospace;font-size:13px}
code{background:rgba(59,130,246,.1);padding:2px 6px;border-radius:4px;color:var(--accent)}
pre code{background:none;padding:0;color:var(--text)}
table{width:100%;border-collapse:collapse;margin:16px 0}
th,td{padding:12px;text-align:left;border-bottom:1px solid var(--border)}
th{color:var(--muted);font-weight:600;font-size:12px;text-transform:uppercase}
tr:hover td{background:rgba(59,130,246,.05)}
.badge{display:inline-block;padding:2px 8px;border-radius:12px;font-size:12px;font-weight:500}
.badge-green{background:rgba(16,185,129,.2);color:var(--green)}
.badge-yellow{background:rgba(245,158,11,.2);color:var(--yellow)}
.badge-red{background:rgba(239,68,68,.2);color:var(--red)}
.badge-blue{background:rgba(59,130,246,.2);color:var(--accent)}
.footer{margin-top:60px;padding-top:20px;border-top:1px solid var(--border);color:var(--muted);font-size:13px}
@media print{.sidebar{display:none}.container{grid-template-columns:1fr}}
</style>
</head>
<body>
<div class="container">
<nav class="sidebar">
<h2>目录</h2>
<a href="#arch">系统架构</a>
<a href="#install">安装部署</a>
<a href="#database">数据库管理</a>
<a href="#rbac">RBAC 权限</a>
<a href="#adapters">适配器框架</a>
<a href="#security">安全配置</a>
<a href="#monitoring">监控告警</a>
<a href="#troubleshoot">故障排除</a>
<a href="#api">API 参考</a>
<a href="#dev">开发指南</a>
</nav>
<main class="content">
<h1>SREv4 管理手册</h1>
<p>系统管理员文档 — 部署、配置、维护与扩展</p>

<section id="arch">
<h2>系统架构</h2>
<h3>技术栈</h3>
<table>
<tr><th>层</th><th>技术</th><th>说明</th></tr>
<tr><td>前端</td><td>React 18 + Vite 5 + TypeScript</td><td>SPA 单页应用</td></tr>
<tr><td>后端</td><td>FastAPI + SQLAlchemy 2.0 async</td><td>异步 REST API</td></tr>
<tr><td>数据库</td><td>SQLite (开发) / PostgreSQL (生产)</td><td>ORM 映射</td></tr>
<tr><td>认证</td><td>JWT + bcrypt</td><td>无状态认证</td></tr>
<tr><td>适配器</td><td>AdapterFactory + PlatformAdapter ABC</td><td>多平台抽象层</td></tr>
</table>

<h3>项目结构</h3>
<div class="code-block"><div class="code-header">SREv4 项目目录</div><pre><code>SREv4/
├── backend/                    # 后端
│   ├── app/
│   │   ├── api/v1/            # V2 API 路由 (8 个模块)
│   │   ├── services/v2/       # V2 服务层 (8 个服务)
│   │   ├── core/              # 凭证、registry、安全
│   │   ├── models/            # ORM 模型 (20+ 表)
│   │   ├── adapters/          # 适配器框架
│   │   ├── repositories/      # 数据访问层
│   │   └── main.py            # FastAPI 入口
│   ├── tests/                 # 515+ 测试
│   ├── alembic/               # 数据库迁移
│   └── data/                  # SQLite 数据库
├── frontend/                   # 前端
│   ├── src/
│   │   ├── pages/             # 8 个页面
│   │   ├── api/               # API 客户端
│   │   ├── components/        # UI 组件
│   │   └── stores/            # Zustand 状态
│   └── package.json
├── scripts/                    # 启动脚本 (10 个)
├── docs/                       # 文档
└── database/                   # 数据库初始化</code></pre></div>
</section>

<section id="install">
<h2>安装与部署</h2>
<h3>开发环境安装</h3>
<div class="code-block"><div class="code-header">后端</div><pre><code>cd backend
python -m venv venv
venv\Scripts\activate          # Windows
source venv/bin/activate       # Mac/Linux
pip install -r requirements.txt</code></pre></div>
<div class="code-block"><div class="code-header">前端</div><pre><code>cd frontend
npm install</code></pre></div>
<div class="code-block"><div class="code-header">一键启动</div><pre><code>cd ..
scripts\start.bat              # Windows
./scripts/start.sh             # Mac/Linux</code></pre></div>

<h3>生产环境部署</h3>
<div class="code-block"><div class="code-header">Docker Compose</div><pre><code>docker-compose up -d
# 或单容器
docker build -t sre-backend ./backend
docker run -p 8001:8001 -v data:/app/data sre-backend</code></pre></div>
</section>

<section id="database">
<h2>数据库管理</h2>
<h3>核心表结构</h3>
<table>
<tr><th>表名</th><th>说明</th><th>关键字段</th></tr>
<tr><td>platforms</td><td>平台配置</td><td>name, platform_type, host, password(加密)</td></tr>
<tr><td>assets</td><td>资产</td><td>name, asset_type, platform, status</td></tr>
<tr><td>users</td><td>用户</td><td>username, password_hash, role</td></tr>
<tr><td>permissions</td><td>权限</td><td>role, resource, action</td></tr>
<tr><td>audit_logs_v2</td><td>审计日志</td><td>username, action, resource, status</td></tr>
<tr><td>check_units</td><td>巡检项</td><td>name, category, severity</td></tr>
<tr><td>alerts</td><td>告警</td><td>title, severity, status</td></tr>
</table>

<h3>数据库迁移</h3>
<div class="code-block"><div class="code-header">Alembic 迁移</div><pre><code># 创建迁移
alembic revision --autogenerate -m "描述"

# 应用迁移
alembic upgrade head

# 回滚
alembic downgrade -1</code></pre></div>
</section>

<section id="rbac">
<h2>RBAC 权限管理</h2>
<h3>角色定义</h3>
<table>
<tr><th>角色</th><th>权限</th><th>说明</th></tr>
<tr><td><span class="badge badge-red">admin</span></td><td>完全访问</td><td>所有操作</td></tr>
<tr><td><span class="badge badge-blue">operator</span></td><td>读取 + 执行</td><td>可读 + 执行操作，无 CRUD</td></tr>
<tr><td><span class="badge badge-green">viewer</span></td><td>只读</td><td>仅查看，无操作</td></tr>
</table>

<h3>权限矩阵</h3>
<table>
<tr><th>资源</th><th>admin</th><th>operator</th><th>viewer</th></tr>
<tr><td>platform</td><td>CRUD</td><td>R</td><td>R</td></tr>
<tr><td>asset</td><td>CRUD</td><td>R</td><td>R</td></tr>
<tr><td>inspection</td><td>CRUD</td><td>R+execute</td><td>R</td></tr>
<tr><td>operation</td><td>CRUD</td><td>R+execute</td><td>R</td></tr>
<tr><td>user</td><td>CRUD</td><td>-</td><td>R</td></tr>
</table>

<h3>Bootstrap 流程</h3>
<ol>
<li>系统首次启动时，用户表为空</li>
<li>第一个通过 API 创建的用户自动成为 admin（无需认证）</li>
<li>admin 可以 seed RBAC 权限矩阵</li>
<li>后续用户创建需要 admin 权限</li>
</ol>
</section>

<section id="adapters">
<h2>适配器框架</h2>
<h3>适配器架构</h3>
<ul>
<li><strong>PlatformAdapter</strong>：抽象基类，定义 connect/disconnect/test_connection/execute</li>
<li><strong>AdapterFactory</strong>：注册表模式，register/create/health_check_all</li>
<li><strong>NormalizedVM/Host/Datastore</strong>：跨平台归一化资源模型</li>
</ul>

<h3>支持矩阵</h3>
<table>
<tr><th>平台</th><th>Live Migration</th><th>V2V</th><th>API</th></tr>
<tr><td>vSphere</td><td><span class="badge badge-green">vMotion</span></td><td><span class="badge badge-green">virt-v2v</span></td><td>pyVmomi</td></tr>
<tr><td>KVM</td><td><span class="badge badge-green">virsh migrate</span></td><td><span class="badge badge-green">qemu-img</span></td><td>libvirt</td></tr>
<tr><td>FusionCompute</td><td><span class="badge badge-yellow">DRM</span></td><td><span class="badge badge-yellow">计划中</span></td><td>REST SDK</td></tr>
<tr><td>CNware</td><td><span class="badge badge-yellow">计划中</span></td><td><span class="badge badge-yellow">计划中</span></td><td>厂商 SDK</td></tr>
<tr><td>OpenStack</td><td><span class="badge badge-green">Live Migrate</span></td><td><span class="badge badge-green">支持</span></td><td>openstacksdk</td></tr>
</table>
</section>

<section id="security">
<h2>安全配置</h2>
<h3>凭据加密</h3>
<ul>
<li><strong>算法</strong>：AES-256-GCM（PBKDF2 密钥派生 + Fernet）</li>
<li><strong>JWT</strong>：python-jose，HS256，24h 过期</li>
<li><strong>密码</strong>：bcrypt 哈希</li>
</ul>
<h3>环境变量</h3>
<div class="code-block"><div class="code-header">.env</div><pre><code>JWT_SECRET_KEY=your-secret-key-change-in-production
APP_ENV=production
CORS_ORIGINS=http://localhost:3000,https://your-domain.com
DATABASE_URL=postgresql://user:pass@host/sre</code></pre></div>
</section>

<section id="monitoring">
<h2>监控与告警</h2>
<h3>健康检查</h3>
<div class="code-block"><div class="code-header">GET /health</div><pre><code>curl http://localhost:8001/health
# {"status":"ok","version":"4.0.0"}</code></pre></div>
<h3>日志配置</h3>
<div class="code-block"><div class="code-header">结构化日志 (structlog)</div><pre><code># 开发模式（彩色输出）
LOG_LEVEL=debug python -m uvicorn app.main:app

# 生产模式（JSON 输出）
LOG_FORMAT=json python -m uvicorn app.main:app</code></pre></div>
</section>

<section id="troubleshoot">
<h2>故障排除</h2>
<div class="card"><div class="card-title">后端无法启动</div><p>检查 Python 版本 (>=3.10)、依赖安装、端口是否被占用。</p></div>
<div class="card"><div class="card-title">前端无法连接后端</div><p>检查 CORS 配置、API 地址是否正确。前端默认直连 http://localhost:8001。</p></div>
<div class="card"><div class="card-title">数据库锁定</div><p>SQLite 不支持高并发，生产环境建议使用 PostgreSQL。</p></div>
<div class="card"><div class="card-title">JWT 认证失败</div><p>检查 JWT_SECRET_KEY 是否一致，token 是否过期（24h）。</p></div>
</section>

<section id="api">
<h2>API 参考</h2>
<h3>认证</h3>
<p>所有 API 需要 header：<code>Authorization: Bearer &lt;token&gt;</code></p>
<h3>核心端点</h3>
<table>
<tr><th>方法</th><th>路径</th><th>说明</th><th>权限</th></tr>
<tr><td>POST</td><td>/api/v1/rbac/users</td><td>创建用户</td><td>admin</td></tr>
<tr><td>GET</td><td>/api/v1/rbac/users</td><td>用户列表</td><td>任意</td></tr>
<tr><td>POST</td><td>/api/v1/rbac/seed</td><td>SeRBAC</td><td>admin</td></tr>
<tr><td>POST</td><td>/api/v1/platforms</td><td>注册平台</td><td>admin</td></tr>
<tr><td>GET</td><td>/api/v1/platforms</td><td>平台列表</td><td>任意</td></tr>
<tr><td>POST</td><td>/api/v1/platforms/{id}/sync</td><td>同步设备</td><td>operator+</td></tr>
<tr><td>POST</td><td>/api/v1/operations/execute</td><td>执行操作</td><td>operator+</td></tr>
<tr><td>GET</td><td>/api/v1/operations</td><td>操作目录</td><td>任意</td></tr>
<tr><td>POST</td><td>/api/v1/inspection/run</td><td>运行巡检</td><td>operator+</td></tr>
<tr><td>GET</td><td>/api/v1/alerts</td><td>告警列表</td><td>任意</td></tr>
<tr><td>PUT</td><td>/api/v1/alerts/{id}/acknowledge</td><td>确认告警</td><td>operator+</td></tr>
</table>
</section>

<section id="dev">
<h2>开发指南</h2>
<h3>添加新平台适配器</h3>
<div class="code-block"><div class="code-header">步骤</div><pre><code>1. 创建 app/adapters/my_platform.py
2. 继承 PlatformAdapter ABC
3. 实现 connect/disconnect/test_connection/execute
4. 使用 AdapterFactory.register() 注册
5. 添加测试（最低 80% 覆盖）</code></pre></div>
<h3>添加新 API 端点</h3>
<div class="code-block"><div class="code-header">步骤</div><pre><code>1. 定义模型（models/）
2. 创建服务（services/v2/）
3. 创建 API 路由（api/v1/）
4. 添加测试（tests/）
5. 注册路由（api/router.py）</code></pre></div>
<h3>运行测试</h3>
<div class="code-block"><div class="code-header">pytest</div><pre><code># 全部测试
cd backend && python -m pytest tests/ -v

# 覆盖率
python -m pytest tests/ --cov=app --cov-report=html

# 特定模块
python -m pytest tests/services/v2/ -v</code></pre></div>
</section>

<div class="footer">
<p>SREv4 v4.0.0 | 管理手册 | 最后更新: 2026-07-08</p>
</div>
</main>
</div>
</body>
</html>"""

import os
os.makedirs('C:/Users/steven/Downloads/SREv4/docs', exist_ok=True)
with open('C:/Users/steven/Downloads/SREv4/docs/admin.html', 'w', encoding='utf-8') as f:
    f.write(html)
print(f'admin.html created: {len(html)} bytes')
