# Engineer Assist Backend — V3.1 SRE Platform

Production-grade FastAPI backend for the SRE Intelligent Operations Platform.

## Architecture

```
API Layer (FastAPI routes)
    ↓
Service Layer (business logic)
    ↓
Repository Layer (database access)
    ↓
Database (PostgreSQL via SQLAlchemy 2.0 async)
```

### Key Design Decisions

- **SQLAlchemy 2.0 async**: Uses `async_sessionmaker` and `AsyncSession` throughout
- **Pydantic v2**: All request/response schemas use `model_validator`, `ConfigDict`
- **Repository pattern**: No raw SQL in API routes; all DB access via repositories
- **Dependency injection**: FastAPI's `Depends()` for services, sessions, and auth
- **Structured logging**: `structlog` with JSON output for production, console for dev
- **Custom exception hierarchy**: `AppException` subclasses return structured error responses
- **Rule-based intent recognition**: Maps natural language to atomic operations without LLM dependency

## Quick Start

```bash
# Install dependencies
pip install -r requirements.txt
pip install -e ".[dev]"  # include test dependencies

# Set environment variables (or create .env file)
export DATABASE_URL="postgresql://user:pass@localhost:5432/engineer_assist"
export JWT_SECRET_KEY="your-secret-key-here"
export DEBUG=true

# Run the application
uvicorn app.main:app --reload --port 8688

# Run tests
pytest

# Run tests with coverage
pytest --cov=app --cov-report=term-missing
```

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | `/health` | Liveness probe |
| GET | `/ready` | Readiness probe |
| GET | `/api/v1/assets` | List/search assets |
| GET | `/api/v1/assets/{id}` | Get asset details |
| POST | `/api/v1/assets` | Create asset |
| PATCH | `/api/v1/assets/{id}` | Update asset |
| DELETE | `/api/v1/assets/{id}` | Delete asset |
| POST | `/api/v1/assets/{id}/actions` | Execute quick action |
| GET | `/api/v1/alerts` | List/filter alerts |
| PUT | `/api/v1/alerts/{id}/acknowledge` | Acknowledge alert |
| PUT | `/api/v1/alerts/{id}/resolve` | Resolve alert |
| GET | `/api/v1/operations` | List operations |
| POST | `/api/v1/operations` | Create operation |
| PUT | `/api/v1/operations/{id}/approve` | Approve operation |
| PUT | `/api/v1/operations/{id}/reject` | Reject operation |
| POST | `/api/v1/chat` | AI Agent chat |
| GET | `/api/v1/dashboard/summary` | Dashboard summary |
| GET | `/api/v1/dashboard/trends` | Dashboard trends |
| GET | `/api/v1/atomics` | List atomic operations |
| GET | `/api/v1/atomics/{id}` | Get atomic operation |

## Atomic Operations

The registry contains 64 atomic operations across 9 categories:
- **infra**: Network reachability, DNS, traceroute, certificates
- **compute**: VM lifecycle, host management, resource monitoring
- **storage**: Disk usage, LUN status, snapshots, volume management
- **network**: VLAN, firewall rules, load balancer management
- **database**: Health checks, replication, slow queries, backups
- **security**: Vulnerability scans, patch status, compliance
- **monitoring**: Alerts, metrics, thresholds, log search
- **backup**: Create, restore, verify, retention
- **maintenance**: OS updates, services, config, cleanup

## Chat Intent Recognition

The rule-based intent recognizer maps Chinese/English natural language to operations:

| Input | Intent | Operations |
|-------|--------|------------|
| `web-01 连接超时` | diagnose | infra.ping, compute.vm_status |
| `重启 web-01` | restart | compute.vm_restart |
| `关机 db-01` | shutdown | compute.vm_stop |
| `启动 web-01` | power_on | compute.vm_start |
| `创建 web-01 快照` | snapshot | compute.vm_snapshot |
| `查看告警` | check_alerts | monitoring.alert_check |
| `帮助` | help | (help text) |

## Project Structure

```
backend/
├── app/
│   ├── main.py              # FastAPI app factory
│   ├── config.py             # Settings (pydantic-settings)
│   ├── dependencies.py       # Shared dependencies
│   ├── exceptions.py         # Custom exception hierarchy
│   ├── middleware/            # Audit, error handler, request ID
│   ├── api/v1/               # Route handlers
│   ├── models/               # SQLAlchemy ORM models
│   ├── schemas/              # Pydantic request/response schemas
│   ├── services/             # Business logic layer
│   ├── repositories/         # Database access layer
│   └── core/                 # Database, security, registry
├── tests/                    # pytest-asyncio tests
├── pyproject.toml
└── requirements.txt
```
