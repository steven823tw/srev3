# Changelog

All notable changes to this project will be documented in this file.

## [3.1.0] - 2026-05-30

### Phase 4 -- Production Readiness (Weeks 13-16)

#### Frontend Polish
- Enhanced Toast notifications with auto-dismiss progress bar and pause-on-hover
- StatusBar with live API connection health polling (30s interval) and latency display
- Responsive sidebar with mobile overlay mode, backdrop, and auto-collapse on route change
- Complete CSS animation library: slide-up, slide-down, fade-in, fade-out, scale-in, bounce, shimmer, spin

#### Backend Polish
- Added database health check endpoint (`GET /health/db`) with SELECT 1 latency measurement
- Added Redis health check endpoint (`GET /health/redis`) with PING latency measurement
- Enhanced readiness probe (`GET /ready`) with dependency aggregation (DB + Redis)
- Audit middleware now logs ALL HTTP methods to structured logger (GET/HEAD/OPTIONS/POST/PUT/PATCH/DELETE)
- Mutating methods additionally persisted to audit_logs table for compliance
- Added dashboard and atomics to audit path-to-action mapping
- Comprehensive environment variable documentation in config.py (15 variables)
- Extended health test suite with 4 new tests (readiness, db, redis)

#### Documentation
- Created Phase 4 completion report (PHASE4_COMPLETE.md)
- Created comprehensive final report (FINAL_REPORT.md)
- Updated README.md with final project status, quick start, and documentation index
- Updated CHANGELOG.md with P2, P3, P4 entries

### Phase 3 -- Command Assistant (Weeks 9-12)

#### Intent Recognition
- IntentRecognizer with 15+ regex patterns: diagnose, restart, shutdown, power_on, snapshot, check_alerts, check_resources, disk_usage, network_check, check_status, service_restart, service_status, dns_check, help, general
- Each intent maps to recommended atomic operations with risk levels

#### Command Recommendation
- ChatService command recommendation engine with parameter auto-fill
- Risk assessment (low/medium/high) per recommendation
- Estimated duration display per command

#### Operation Workflow
- OperationService lifecycle: create -> approve -> execute -> complete
- OperationExecutor with step-by-step execution and rollback support
- Full audit logging for all operation state transitions

#### Chat UI Components
- RecommendationCard: displays recommended commands with risk, duration, and steps
- StepProgress: visual progress indicator for multi-step operations
- ConfirmDialog: confirmation modal before executing operations

#### Operation UI Components
- OperationsView: paginated operation list with status filtering
- OperationCard: operation summary with status badge and timeline
- OperationDetail: full operation detail with step-by-step results

### Phase 2 -- Visualization (Weeks 5-8)

#### Data Visualization
- TrendChart: CPU/Memory 7-day trend line chart (Recharts)
- AlertDistribution: alert severity distribution pie chart (Recharts)
- ResourceUsage: cluster resource usage bar chart (Recharts)
- DashboardView enhanced with all chart components

#### Visual Enhancements
- CommandPalette: Ctrl+K global search modal with fuzzy matching
- AlertCard P0/P1 visual enhancement with pulse animation and left accent border
- Skeleton loading components: SkeletonCard, SkeletonTable, SkeletonRow, SkeletonChart
- Keyboard shortcuts: Ctrl+K (search), Esc (close modal), / (focus chat)

#### Backend Enhancements
- ChatService expanded to 15+ intent recognition patterns
- OperationExecutor with state tracking and rollback capability
- Audit middleware with structured logging and database persistence

### Phase 1 -- Foundation (Weeks 1-4)

#### Project Setup
- Created v3.1 project structure
- Project charter (PROJECT_CHARTER.md)
- API contract (API_CONTRACT.md)
- Shared types (SHARED_TYPES.md)
- Coding standards (CODING_STANDARDS.md)
- Testing strategy (TESTING_STRATEGY.md)
- Contributing guide (CONTRIBUTING.md)
- Deployment guide (DEPLOYMENT.md)
- Docker Compose development environment
- .gitignore configuration

#### Database
- PostgreSQL 16 schema (818 lines)
- Support for 10,000+ devices, 100K+ alerts/month
- 10 core tables: assets, alerts, operations, operation_steps, audit_logs, skills, conversations, platforms, users, asset_metrics
- 40+ indexes for query performance
- Partition strategy: alerts, audit_logs, asset_metrics by month
- Alembic migration scripts
- Seed data generator

#### Backend
- FastAPI application architecture
- API endpoint specification
- Intent recognition engine design
- Error handling hierarchy

#### Frontend
- React + TypeScript project structure
- Component library design (ui/, layout/, chat/, dashboard/, resources/, alerts/, operations/)
- State management design (Zustand stores)
- API hooks design (TanStack Query)
- Dark theme token definitions

### Design Decisions

- **Engineer Assist Philosophy**: AI does not replace the engineer -- it helps the engineer find the right operation faster
- **Layered Architecture**: API -> Service -> Repository -> Database
- **Type Safety**: Full-stack TypeScript + Python type hints
- **Audit First**: All operations must have audit logs
- **Partition Strategy**: Large tables partitioned by month with automatic cleanup
