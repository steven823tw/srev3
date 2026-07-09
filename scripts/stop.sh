#!/usr/bin/env bash
# ============================================================
#  SREv4 — Stop All Services (Linux / macOS)
#  ------------------------------------------------------------
#  Kills any process listening on port 8001 (backend) or
#  port 3000 (frontend).
#
#  Usage:  chmod +x stop.sh && ./stop.sh
# ============================================================

set -euo pipefail

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

info()  { echo -e "${YELLOW}[INFO]${NC}  $*"; }
ok()    { echo -e "${GREEN}[OK]${NC}    $*"; }
err()   { echo -e "${RED}[ERROR]${NC} $*"; }

echo ""
echo "================================================"
echo "  SREv4 — Stopping All Services"
echo "================================================"
echo ""

# ---- Stop backend (port 8001) ---------------------------------------------
info "Checking port 8001 (backend)..."
BACKEND_PID=""
if command -v lsof &>/dev/null; then
    BACKEND_PID=$(lsof -i :8001 -sTCP:LISTEN -t 2>/dev/null | head -1)
elif command -v fuser &>/dev/null; then
    BACKEND_PID=$(fuser 8001/tcp 2>/dev/null | tr -d ' ')
elif command -v ss &>/dev/null; then
    BACKEND_PID=$(ss -tlnp 2>/dev/null | grep ':8001 ' | grep -oP 'pid=\K[0-9]+' | head -1)
fi

if [ -n "$BACKEND_PID" ]; then
    info "Stopping PID $BACKEND_PID on port 8001..."
    kill "$BACKEND_PID" 2>/dev/null || kill -9 "$BACKEND_PID" 2>/dev/null || true
    ok "Backend stopped."
else
    ok "No process found on port 8001."
fi

# ---- Stop frontend (port 3000) --------------------------------------------
info "Checking port 3000 (frontend)..."
FRONTEND_PID=""
if command -v lsof &>/dev/null; then
    FRONTEND_PID=$(lsof -i :3000 -sTCP:LISTEN -t 2>/dev/null | head -1)
elif command -v fuser &>/dev/null; then
    FRONTEND_PID=$(fuser 3000/tcp 2>/dev/null | tr -d ' ')
elif command -v ss &>/dev/null; then
    FRONTEND_PID=$(ss -tlnp 2>/dev/null | grep ':3000 ' | grep -oP 'pid=\K[0-9]+' | head -1)
fi

if [ -n "$FRONTEND_PID" ]; then
    info "Stopping PID $FRONTEND_PID on port 3000..."
    kill "$FRONTEND_PID" 2>/dev/null || kill -9 "$FRONTEND_PID" 2>/dev/null || true
    ok "Frontend stopped."
else
    ok "No process found on port 3000."
fi

# ---- Kill any lingering processes by name ---------------------------------
info "Checking for lingering processes..."
if pgrep -f "uvicorn" > /dev/null 2>&1; then
    pkill -f "uvicorn" 2>/dev/null || true
    ok "Killed lingering uvicorn processes."
fi
if pgrep -f "vite" > /dev/null 2>&1; then
    pkill -f "vite" 2>/dev/null || true
    ok "Killed lingering vite processes."
fi

echo ""
echo "================================================"
ok "All SREv4 services stopped."
echo "================================================"
echo ""
