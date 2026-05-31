# V3.1 -- Engineer Assist Intelligent Operations Platform

> **Let everyone in the data center do first-line operations.**

## Project Status

| Phase | Name | Status | Tests |
|-------|------|--------|-------|
| P1 | Foundation | Complete | 133/133 |
| P2 | Visualization | Complete | 196/196 |
| P3 | Command Assistant | Complete | 196/196 |
| P4 | Production Readiness | Complete | 198/198 |

**All 198 tests passing (144 backend + 31 frontend + 23 E2E).**

## Quick Start

```bash
# 1. Start infrastructure
docker compose up -d

# 2. Backend
cd backend
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
alembic upgrade head
python scripts/seed.py
uvicorn app.main:app --reload --port 8688

# 3. Frontend
cd frontend
npm install
npm run dev

# 4. Open
# http://localhost:5173
```

### Verify Health

```bash
curl http://localhost:8688/health        # Liveness
curl http://localhost:8688/ready         # Readiness (checks DB + Redis)
curl http://localhost:8688/health/db     # Database connectivity
curl http://localhost:8688/health/redis  # Redis connectivity
```

## Architecture

```
+-------------------------------------------------+
|  Frontend (React + TypeScript + Vite)           |
|  Chat | Dashboard | Resources | Alerts | Ops    |
+-------------------------------------------------+
|  API Layer (FastAPI + OpenAPI 3.1)              |
|  /api/v1/chat | /assets | /alerts | /operations |
+-------------------------------------------------+
|  Service Layer                                  |
|  ChatService | AssetService | AlertService      |
+-------------------------------------------------+
|  Repository Layer (SQLAlchemy 2.0 async)        |
+-------------------------------------------------+
|  PostgreSQL 16 + TimescaleDB | Redis 7          |
+-------------------------------------------------+
```

## Documentation

| Document | Path | Description |
|----------|------|-------------|
| Project Charter | `docs/PROJECT_CHARTER.md` | Vision, principles, milestones |
| Architecture | `docs/ARCHITECTURE.md` | System design, data flow |
| API Contract | `docs/API_CONTRACT.md` | Endpoint specifications |
| API Documentation | `docs/API_CONTRACT.md` | Full API reference |
| Component Documentation | `docs/FINAL_REPORT.md` | All component descriptions |
| Database Design | `db/README.md` | Schema, indexes, partitioning |
| Backend Docs | `backend/README.md` | Endpoints, auth, error handling |
| Frontend Docs | `frontend/README.md` | Components, state, routing |
| Deployment Guide | `docs/DEPLOYMENT.md` | Docker, env vars, monitoring |
| Testing Strategy | `docs/TESTING_STRATEGY.md` | Test approach and coverage |
| Coding Standards | `docs/CODING_STANDARDS.md` | Style and conventions |
| Contributing | `docs/CONTRIBUTING.md` | Development workflow |
| Integration Guide | `docs/INTEGRATION_GUIDE.md` | Platform adapter integration |
| Phase 1 Report | `docs/PHASE1_COMPLETE.md` | Foundation phase results |
| Phase 2 Report | `docs/PHASE2_COMPLETE.md` | Visualization phase results |
| Phase 3 Report | `docs/PHASE3_COMPLETE.md` | Command assistant phase results |
| Phase 4 Report | `docs/PHASE4_COMPLETE.md` | Production readiness phase results |
| Final Report | `docs/FINAL_REPORT.md` | Comprehensive project summary |
| Changelog | `CHANGELOG.md` | Version history |

## Development

```bash
# Run all tests
cd backend && pytest
cd frontend && npm run test
cd tests/e2e && npx playwright test

# Type checking
cd backend && mypy app/
cd frontend && npx tsc --noEmit

# Code style
cd backend && ruff check app/
cd frontend && npm run lint
```

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | `/health` | Liveness probe |
| GET | `/ready` | Readiness probe (DB + Redis) |
| GET | `/health/db` | Database health |
| GET | `/health/redis` | Redis health |
| GET | `/api/v1/assets` | List assets |
| GET | `/api/v1/assets/{id}` | Get asset |
| POST | `/api/v1/assets/{id}/actions` | Execute action |
| GET | `/api/v1/alerts` | List alerts |
| PUT | `/api/v1/alerts/{id}/acknowledge` | Acknowledge alert |
| PUT | `/api/v1/alerts/{id}/resolve` | Resolve alert |
| GET | `/api/v1/operations` | List operations |
| POST | `/api/v1/operations` | Create operation |
| PUT | `/api/v1/operations/{id}/approve` | Approve operation |
| PUT | `/api/v1/operations/{id}/reject` | Reject operation |
| POST | `/api/v1/chat` | AI agent chat |
| GET | `/api/v1/dashboard/summary` | Dashboard stats |
| GET | `/api/v1/dashboard/trends` | Trend data |
| GET | `/api/v1/atomics` | List atomic operations |
| GET | `/api/v1/atomics/{id}` | Get atomic details |

## Directory Structure

```
v3.1/
├── docs/              # Project documentation (18 files)
├── db/                # Database schema + migrations + seed data
├── backend/           # FastAPI backend (Python)
├── frontend/          # React frontend (TypeScript)
├── tests/             # E2E + integration tests
├── docker-compose.yml # Local development environment
├── CHANGELOG.md       # Version history
└── README.md          # This file
```
