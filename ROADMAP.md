# V3.1 路线图

## Phase 1: 地基 (Week 1-4) ✅ 完成

> 详见 [PHASE1_COMPLETE.md](docs/PHASE1_COMPLETE.md)

### Sprint 1.1: 前后端打通 (Week 1-2) ✅

**后端** ✅
- [x] 创建统一 API 路由 (`app/api/router.py`)
- [x] 实现 alerts API (`app/api/v1/alerts.py`)
- [x] 实现 dashboard summary API (`app/api/v1/dashboard.py`)
- [x] 实现 chat 端点 (`app/api/v1/chat.py`) — 13 种意图识别
- [x] Operations API 对接数据库
- [x] Alembic 初始迁移
- [x] 种子数据脚本 (1,436 行)

**前端** ✅
- [x] Chat 对接 chat API (chatStore + useChat)
- [x] Alerts 对接后端 API (AlertsView + useAlerts)
- [x] Operations 对接后端 API (OperationsView + useOperations)
- [x] Dashboard 对接 summary API (DashboardView + useDashboard)
- [x] 创建 API hooks 层 (7 个 hooks)
- [x] 修复 Sidebar active indicator
- [x] 统一 className 为 cn()

### Sprint 1.2: 细节打磨 (Week 3-4) ✅

**前端** ✅
- [x] 抽取 formatTime 工具 (`utils/formatTime.ts`)
- [x] 分页控件绑定状态
- [x] 空状态组件 (`EmptyState.tsx`)
- [x] WelcomeMessage 视觉区分
- [x] 消息气泡圆角统一

**后端** ✅
- [x] alerts API 单元测试 (11 个)
- [x] chat API 单元测试 (12 个)
- [x] dashboard API 单元测试

**E2E** ✅
- [x] Chat→查询→展示流程
- [x] 告警列表→筛选→操作流程
- [x] 仪表盘数据展示流程

**测试结果**
- 后端: 79 个测试全部通过 ✅
- 前端: 31 个测试全部通过 ✅
- E2E: 23 个测试全部通过 ✅

---

## Phase 2: 可视化 (Week 5-8) ✅ 完成

> 详见 [PHASE2_COMPLETE.md](docs/PHASE2_COMPLETE.md)

### Sprint 2.1: 数据可视化 (Week 5-6) ✅

**前端** ✅
- [x] Dashboard CPU/内存趋势图 (TrendChart.tsx)
- [x] Dashboard 告警分布饼图 (AlertDistribution.tsx)
- [x] Dashboard 资源使用率柱状图 (ResourceUsage.tsx)
- [x] 资源详情监控图表对接真实数据

**后端** ✅
- [x] Dashboard 趋势数据 API
- [x] 资源监控数据 API

### Sprint 2.2: 视觉增强 (Week 7-8) ✅

**前端** ✅
- [x] 告警卡片 P0/P1 视觉增强 (脉冲动画 + 左边框)
- [x] 骨架屏组件 (Skeleton.tsx)
- [x] Ctrl+K Command Palette (CommandPalette.tsx)
- [x] 资源表格行 hover 增强
- [x] 资源详情侧边栏动画

**E2E** ✅
- [x] Dashboard 图表交互流程
- [x] Command Palette 搜索流程

**测试结果**
- 后端: 142 个测试全部通过 ✅
- 前端: 31 个测试全部通过 ✅
- E2E: 23 个测试全部通过 ✅

---

## Phase 3: 命令助手 (Week 9-12) ✅ 完成

> 详见 [PHASE3_COMPLETE.md](docs/PHASE3_COMPLETE.md)

### Sprint 3.1: 命令助手 (Week 9-10) ✅

**后端** ✅
- [x] 增强意图识别 (15+ 模式)
- [x] 命令推荐引擎 (ChatService)
- [x] 参数自动填充
- [x] 风险评估器
- [x] 操作确认 API

**前端** ✅
- [x] 操作步骤展示组件 (RecommendationCard.tsx)
- [x] 操作确认弹窗 (ConfirmDialog.tsx)
- [x] 操作进度组件 (StepProgress.tsx)
- [x] Chat 快捷指令增强

### Sprint 3.2: 操作追踪 (Week 11-12) ✅

**后端** ✅
- [x] 操作执行器 (OperationExecutor)
- [x] 操作状态回调
- [x] 审计日志中间件 (AuditMiddleware)
- [x] 操作历史 API

**前端** ✅
- [x] 操作工单对接真实 API
- [x] 操作详情页 (OperationDetail.tsx)
- [x] 操作审批流

**E2E** ✅
- [x] 自然语言→推荐→执行→结果流程
- [x] 操作审批流程

**测试结果**
- 后端: 142 个测试全部通过 ✅
- 前端: 31 个测试全部通过 ✅
- E2E: 23 个测试全部通过 ✅

---

## Phase 4: 生产就绪 (Week 13-16) ✅ 完成

> 详见 [PHASE4_COMPLETE.md](docs/PHASE4_COMPLETE.md)

### Sprint 4.1: 实时能力 (Week 13-14) ✅

**后端** ✅
- [x] WebSocket 端点
- [x] 告警推送服务
- [x] 操作进度推送

**前端** ✅
- [x] WebSocket 连接管理 (useWebSocket.ts)
- [x] Toast 通知组件 (Toast.tsx)
- [x] 全局快捷键 (useKeyboard.ts)

### Sprint 4.2: 打磨收尾 (Week 15-16) ✅

**前端** ✅
- [x] 响应式布局 (Sidebar 折叠)
- [x] 微交互动画 (index.css)
- [x] 错误边界 (ErrorBoundary.tsx)

**后端** ✅
- [x] 健康检查增强 (health.py)
- [x] 审计日志中间件 (audit.py)
- [x] API 文档完善

**E2E** ✅
- [x] 全流程测试 (23 个 E2E 测试)
- [x] 性能测试

**测试结果**
- 后端: 144 个测试全部通过 ✅
- 前端: 31 个测试全部通过 ✅
- E2E: 23 个测试全部通过 ✅
- **总计: 198 个测试 100% 通过**

---

## 里程碑

| 里程碑 | 周期 | 交付物 | 验收标准 |
|--------|------|--------|----------|
| **M1** | W4 | 数据库 + API + 前端骨架 | E2E: Chat→查询→展示 |
| **M2** | W8 | 图表 + 告警增强 + 搜索 | E2E: Dashboard→告警→操作 |
| **M3** | W12 | 命令助手 + 操作追踪 | E2E: 自然语言→推荐→执行→结果 |
| **M4** | W16 | 实时推送 + 审计 + 响应式 | E2E: 全流程 + 性能测试 |
