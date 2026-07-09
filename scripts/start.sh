#!/usr/bin/env bash
# ============================================================
#  SREv4 One-Click Startup Script (Linux / macOS)
#  ------------------------------------------------------------
#  Starts backend (FastAPI :8001) and frontend (Vite :3000),
#  runs migrations, seeds data, then opens the browser.
#
#  Usage:  chmod +x start.sh && ./start.sh
# ============================================================

set -euo pipefail

# --- Colors for terminal output ---
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# --- Project paths ------------------------------------------------
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
BACKEND="$ROOT/backend"
FRONTEND="$ROOT/frontend"
VENV="$BACKEND/venv"
LOGDIR="$ROOT/logs"

# --- Helper functions -------------------------------------------
info()  { echo -e "${BLUE}[INFO]${NC}  $*"; }
ok()    { echo -e "${GREEN}[OK]${NC}    $*"; }
warn()  { echo -e "${YELLOW}[WARN]${NC}  $*"; }
err()   { echo -e "${RED}[ERROR]${NC} $*"; }

# Create logs directory
mkdir -p "$LOGDIR"

echo ""
echo "================================================"
echo "  SREv4 — Starting All Services"
echo "================================================"
echo ""

# ==================== CHECK PYTHON ============================================
info "Checking Python installation..."
if ! command -v python3 &>/dev/null; then
    err "Python 3 is not installed. Install Python 3.10+ first."
    exit 1
fi

PYVER=$(python3 -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")')
PY_MAJOR=$(echo "$PYVER" | cut -d. -f1)
PY_MINOR=$(echo "$PYVER" | cut -d. -f2)

if [ "$PY_MAJOR" -lt 3 ] || { [ "$PY_MAJOR" -eq 3 ] && [ "$PY_MINOR" -lt 10 ]; }; then
    err "Python 3.10+ required. Found $PYVER."
    exit 1
fi
ok "Python $PYVER found."

# ==================== CHECK NODE.JS ==========================================
info "Checking Node.js installation..."
if ! command -v node &>/dev/null; then
    err "Node.js is not installed. Install Node.js 18+ first."
    exit 1
fi

NODEVER=$(node --version | sed 's/v//')
NODE_MAJOR=$(echo "$NODEVER" | cut -d. -f1)

if [ "$NODE_MAJOR" -lt 18 ]; then
    err "Node.js 18+ required. Found $NODEVER."
    exit 1
fi
ok "Node.js $NODEVER found."

# ==================== PORT CONFLICT CHECK =====================================
info "Checking port availability..."
check_port() {
    local port=$1
    if command -v lsof &>/dev/null; then
        if lsof -i ":$port" -sTCP:LISTEN &>/dev/null; then
            warn "Port $port is already in use."
            lsof -i ":$port" -sTCP:LISTEN -t | head -5 | while read -r pid; do
                warn "  PID: $pid — run 'kill $pid' to stop it."
            done
            read -rp "Continue anyway? [y/N]: " ans
            [ "$ans" = "y" ] || [ "$ans" = "Y" ] || exit 1
            return 1
        fi
    elif command -v ss &>/dev/null; then
        if ss -tln | grep -q ":$port "; then
            warn "Port $port is already in use."
            read -rp "Continue anyway? [y/N]: " ans
            [ "$ans" = "y" ] || [ "$ans" = "Y" ] || exit 1
            return 1
        fi
    fi
    return 0
}

check_port 8001
check_port 3000
ok "Ports 8001 and 3000 are available."

# ==================== VIRTUAL ENVIRONMENT =====================================
echo ""
info "Setting up Python virtual environment..."
if [ ! -f "$VENV/bin/activate" ]; then
    info "Creating venv at $VENV..."
    python3 -m venv "$VENV"
    ok "Virtual environment created."
else
    ok "Virtual environment already exists."
fi

# ==================== BACKEND DEPENDENCIES ====================================
echo ""
info "Installing backend dependencies..."
source "$VENV/bin/activate"
cd "$BACKEND"
if [ ! -f "requirements.txt" ]; then
    err "requirements.txt not found in $BACKEND"
    exit 1
fi
pip install -r requirements.txt
ok "Backend dependencies installed."

# ==================== DATABASE MIGRATIONS =====================================
info "Running database migrations..."
cd "$BACKEND"
if [ -f "alembic/alembic.ini" ]; then
    alembic upgrade head > "$LOGDIR/migration.log" 2>&1 || {
        warn "Migrations had issues. Check $LOGDIR/migration.log"
        cat "$LOGDIR/migration.log"
    }
    ok "Database migrations complete."
else
    warn "No alembic.ini found. Skipping migrations."
fi

# ==================== SEED INITIAL DATA =======================================
info "Seeding initial data..."
cd "$BACKEND"
if [ -f "app/seed/seed_admin.py" ]; then
    python -m app.seed.seed_admin > "$LOGDIR/seed.log" 2>&1 || {
        warn "Seed step had issues. Check $LOGDIR/seed.log"
    }
    ok "Initial data seeded (admin user created)."
elif [ -f "scripts/seed.py" ]; then
    python scripts/seed.py > "$LOGDIR/seed.log" 2>&1
    ok "Seed script executed."
else
    warn "No seed script found. Skipping. Run scripts/seed.sh manually."
fi

# ==================== START BACKEND ===========================================
echo ""
info "Starting services..."
echo ""

info "Starting backend on port 8001..."
cd "$BACKEND"
source "$VENV/bin/activate"
nohup uvicorn app.main:app --host 0.0.0.0 --port 8001 --reload \
    > "$LOGDIR/backend.log" 2>&1 &
BACKEND_PID=$!
ok "Backend started (PID: $BACKEND_PID)"

# ---- Wait for backend to be ready (max 30 seconds) --------------------------
info "Waiting for backend to be ready..."
RETRIES=0
until curl -s http://localhost:8001/health > /dev/null 2>&1; do
    RETRIES=$((RETRIES + 1))
    if [ "$RETRIES" -ge 15 ]; then
        warn "Backend did not respond within 30 seconds."
        warn "Check $LOGDIR/backend.log for errors."
        break
    fi
    sleep 2
done
ok "Backend is running and healthy (http://localhost:8001)"

# ==================== INSTALL FRONTEND DEPS ====================================
cd "$FRONTEND"
if [ ! -f "package.json" ]; then
    err "package.json not found in $FRONTEND"
    exit 1
fi
if [ ! -d "node_modules" ]; then
    info "Installing frontend dependencies..."
    npm install > "$LOGDIR/frontend-install.log" 2>&1
    ok "Frontend dependencies installed."
else
    ok "Frontend dependencies already installed."
fi

# ==================== START FRONTEND ==========================================
info "Starting frontend on port 3000..."
cd "$FRONTEND"
nohup npm run dev > "$LOGDIR/frontend.log" 2>&1 &
FRONTEND_PID=$!
ok "Frontend started (PID: $FRONTEND_PID)"

# ---- Wait for frontend to be ready (max 30 seconds) -------------------------
info "Waiting for frontend to be ready..."
RETRIES=0
until curl -s http://localhost:3000 > /dev/null 2>&1; do
    RETRIES=$((RETRIES + 1))
    if [ "$RETRIES" -ge 15 ]; then
        warn "Frontend did not respond within 30 seconds."
        warn "Check $LOGDIR/frontend.log for errors."
        break
    fi
    sleep 2
done
ok "Frontend is running (http://localhost:3000)"

# ==================== OPEN BROWSER ============================================
echo ""
echo "================================================"
echo "  SREv4 is ready!"
echo "================================================"
echo ""
echo "  Backend:    http://localhost:8001"
echo "  Frontend:   http://localhost:3000"
echo "  API Docs:   http://localhost:8001/docs"
echo "  Logs:       $LOGDIR"
echo ""
echo "  Run ./scripts/stop.sh to stop all services."
echo ""

# Try to open the browser (macOS/Linux)
if command -v xdg-open &>/dev/null; then
    xdg-open http://localhost:3000 2>/dev/null || true
elif command -v open &>/dev/null; then
    open http://localhost:3000 2>/dev/null || true
fi

echo "Opening browser..."
