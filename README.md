# SREv4 — 多平台统一纳管系统

> 一套系统，管所有虚拟化平台

SREv4 是一套面向多虚拟化平台的统一纳管系统，通过适配器框架实现对异构基础设施的统一管理。

## 支持平台

| 平台 | 状态 | Live Migration | V2V 转换 |
|------|------|----------------|----------|
| VMware vSphere | ✅ 完整 | vMotion | virt-v2v |
| KVM/QEMU | ✅ 完整 | virsh migrate | qemu-img |
| 华为 FusionCompute | ✅ 已对接 | DRM | 计划中 |
| CNware 云宏 | 🔧 开发中 | 计划中 | 计划中 |
| OpenStack | 🔧 开发中 | Live Migrate | 支持 |

## 快速开始

### Docker 启动（推荐）

```bash
# 设置 JWT 密钥
export JWT_SECRET_KEY=$(openssl rand -hex 32)

# 启动所有服务
docker compose up -d

# 查看日志
docker compose logs -f
```

启动后访问 http://localhost:3000

### 一键启动

```bash
# Windows
scripts\start.bat

# Linux / Mac
./scripts/start.sh
```

### 手动启动

```bash
# 后端
cd backend
pip install -r requirements.txt
python -m uvicorn app.main:app --port 8001

# 前端
cd frontend
npm install
npm run dev
```

## 项目结构

```
SREv4/
├── backend/                    # FastAPI 后端
│   ├── app/
│   │   ├── api/v1/            # V2 API 路由 (8 个模块)
│   │   ├── services/v2/       # V2 服务层 (8 个服务)
│   │   ├── core/              # 凭证管理、registry、安全
│   │   ├── models/            # ORM 模型 (20+ 表)
│   │   ├── adapters/          # 适配器框架
│   │   └── repositories/      # 数据访问层
│   ├── tests/                 # 515+ 测试
│   └── data/                  # SQLite 数据库
├── frontend/                   # React 前端
│   ├── src/
│   │   ├── pages/             # 8 个页面
│   │   ├── api/               # API 客户端
│   │   ├── components/        # UI 组件
│   │   └── stores/            # 状态管理
│   └── package.json
├── scripts/                    # 启动脚本
│   ├── start.bat / start.sh   # 一键启动
│   ├── stop.bat / stop.sh     # 停止服务
│   ├── seed.bat               # 初始化数据
│   └── status.bat             # 状态检查
├── docs/                       # 文档
│   ├── operation.html         # 操作手册
│   └── admin.html             # 管理手册
└── database/                   # 数据库初始化
```

## 功能模块

- **仪表盘**：系统概览、快捷操作、平台健康
- **平台管理**：注册/编辑/同步 5 种虚拟化平台
- **资源管理**：跨平台 VM/Host/Datastore 查询
- **巡检中心**：6 步巡检流水线
- **告警中心**：告警查看/确认/解决/工单
- **运维操作**：90 个原子操作 + 批量执行
- **迁移中心**：同平台/跨平台迁移（设计中）
- **系统管理**：RBAC 用户/权限/审计日志

## 技术栈

- **前端**：React 18 + Vite 5 + TypeScript + Tailwind CSS + Zustand
- **后端**：FastAPI + SQLAlchemy 2.0 async + Pydantic
- **数据库**：SQLite (开发) / PostgreSQL (生产)
- **认证**：JWT + bcrypt + AES-256-GCM 凭据加密

## 安全特性

- RBAC 权限控制（admin/operator/viewer 三角色）
- AES-256-GCM 凭据加密存储
- JWT 无状态认证
- 审计日志追踪
- CORS 保护

## 文档

- [操作手册](docs/operation.html) — 用户使用指南
- [管理手册](docs/admin.html) — 系统管理员文档

## 测试

```bash
cd backend
python -m pytest tests/ -v           # 全部测试
python -m pytest tests/ --cov=app    # 覆盖率
```

## 版本

v4.0.0 — 2026-07-08
