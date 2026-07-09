@echo off
REM ============================================================
REM  SREv4 One-Click Startup Script (Windows)
REM  ------------------------------------------------------------
REM  Starts backend (FastAPI :8001) and frontend (Vite :3000),
REM  runs migrations, seeds data, then opens the browser.
REM
REM  Usage:  double-click or run from cmd
REM ============================================================

setlocal EnableDelayedExpansion

REM --- Project paths (relative to this script's parent dir) ---
set "SCRIPTDIR=%~dp0"
set "ROOT=%SCRIPTDIR%.."
set "BACKEND=%ROOT%\backend"
set "FRONTEND=%ROOT%\frontend"
set "VENV=%BACKEND%\venv"
set "LOGDIR=%ROOT%\logs"

echo.
echo ================================================
echo   SREv4 — Starting All Services
echo ================================================
echo.

REM ---- Create logs directory if missing -----------------------
if not exist "%LOGDIR%" mkdir "%LOGDIR%"

REM ==================== CHECK PYTHON =========================
echo [1/8] Checking Python installation...
python --version >nul 2>&1
if ERRORLEVEL 1 (
    echo   [ERROR] Python is not installed or not in PATH.
    echo          Download from https://www.python.org/downloads/
    echo          Make sure to check "Add Python to PATH" during install.
    pause
    exit /b 1
)
for /f "tokens=2 delims= " %%v in ('python --version') do set "PYVER=%%v"
echo   [OK] Python %PYVER% found.

REM Extract major.minor for a basic version check
for /f "tokens=1,2 delims=." %%a in ("%PYVER%") do (
    set /a PY_MAJOR=%%a
    set /a PY_MINOR=%%b
)
if %PY_MAJOR% LSS 3 (
    echo   [ERROR] Python 3.10+ required.
    pause
    exit /b 1
)
if %PY_MAJOR% EQU 3 if %PY_MINOR% LSS 10 (
    echo   [ERROR] Python 3.10+ required. Found %PYVER%.
    pause
    exit /b 1
)

REM ==================== CHECK NODE.JS =========================
echo [2/8] Checking Node.js installation...
node --version >nul 2>&1
if ERRORLEVEL 1 (
    echo   [ERROR] Node.js is not installed or not in PATH.
    echo          Download from https://nodejs.org/ (LTS recommended)
    pause
    exit /b 1
)
for /f "tokens=1 delims=v" %%v in ('node --version') do set "NODEVER=%%v"
echo   [OK] Node.js %NODEVER% found.

for /f "tokens=1 delims=." %%a in ("%NODEVER%") do set /a NODE_MAJOR=%%a
if %NODE_MAJOR% LSS 18 (
    echo   [ERROR] Node.js 18+ required. Found %NODEVER%.
    pause
    exit /b 1
)

REM ==================== PORT CONFLICT CHECK ===================
echo [3/8] Checking port availability...
netstat -ano | findstr ":8001 " | findstr "LISTENING" >nul 2>&1
if NOT ERRORLEVEL 1 (
    echo   [WARN] Port 8001 is already in use. Backend may already be running.
    for /f "tokens=5" %%p in ('netstat -ano ^| findstr ":8001 " ^| findstr "LISTENING"') do (
        echo          PID: %%p — run "taskkill /PID %%p /F" to stop it.
    )
    choice /C YN /M "Continue anyway"
    if ERRORLEVEL 2 exit /b 1
)
netstat -ano | findstr ":3000 " | findstr "LISTENING" >nul 2>&1
if NOT ERRORLEVEL 1 (
    echo   [WARN] Port 3000 is already in use. Frontend may already be running.
    for /f "tokens=5" %%p in ('netstat -ano ^| findstr ":3000 " ^| findstr "LISTENING"') do (
        echo          PID: %%p — run "taskkill /PID %%p /F" to stop it.
    )
    choice /C YN /M "Continue anyway"
    if ERRORLEVEL 2 exit /b 1
)
echo   [OK] Ports 8001 and 3000 are available.

REM ==================== VIRTUAL ENVIRONMENT ===================
echo.
echo [4/8] Setting up Python virtual environment...
if not exist "%VENV%\Scripts\activate.bat" (
    echo   Creating venv at %VENV%...
    python -m venv "%VENV%"
    if ERRORLEVEL 1 (
        echo   [ERROR] Failed to create virtual environment.
        pause
        exit /b 1
    )
    echo   [OK] Virtual environment created.
) else (
    echo   [OK] Virtual environment already exists.
)

REM ==================== BACKEND DEPENDENCIES ==================
echo [5/8] Installing backend dependencies...
call "%VENV%\Scripts\activate.bat"
cd /d "%BACKEND%"
if not exist "requirements.txt" (
    echo   [ERROR] requirements.txt not found in %BACKEND%.
    pause
    exit /b 1
)
pip install --quiet -r requirements.txt
if ERRORLEVEL 1 (
    echo   [ERROR] pip install failed.
    pause
    exit /b 1
)
echo   [OK] Backend dependencies installed.

REM ==================== DATABASE MIGRATIONS ===================
echo [6/8] Running database migrations...
cd /d "%BACKEND%"
if exist "alembic\alembic.ini" (
    call "%VENV%\Scripts\activate.bat"
    alembic upgrade head > "%LOGDIR%\migration.log" 2>&1
    if ERRORLEVEL 1 (
        echo   [WARN] Migrations had issues. Check %LOGDIR%\migration.log
        type "%LOGDIR%\migration.log"
    ) else (
        echo   [OK] Database migrations complete.
    )
) else (
    echo   [SKIP] No alembic.ini found. Skipping migrations.
)

REM ==================== SEED INITIAL DATA =====================
echo [7/8] Seeding initial data...
call "%VENV%\Scripts\activate.bat"
cd /d "%BACKEND%"
if exist "app\seed\seed_admin.py" (
    python -m app.seed.seed_admin > "%LOGDIR%\seed.log" 2>&1
    if ERRORLEVEL 1 (
        echo   [WARN] Seed step had issues. Check %LOGDIR%\seed.log
    ) else (
        echo   [OK] Initial data seeded (admin user created).
    )
) else if exist "scripts\seed.py" (
    python scripts\seed.py > "%LOGDIR%\seed.log" 2>&1
    echo   [OK] Seed script executed.
) else (
    echo   [SKIP] No seed script found. Skipping data seeding.
    echo          Run scripts/seed.bat manually to create admin user.
)

REM ==================== START BACKEND ========================
echo.
echo [8/8] Starting services...
echo.
echo   Starting backend on port 8001...
call "%VENV%\Scripts\activate.bat"
cd /d "%BACKEND%"
start "SREv4 Backend" /B cmd /c "uvicorn app.main:app --host 0.0.0.0 --port 8001 --reload > %LOGDIR%\backend.log 2>&1"
set "BACKEND_PID=!ERRORLEVEL!"

REM ---- Wait for backend to be ready (max 30 seconds) ---------
echo   Waiting for backend to be ready...
set /a RETRIES=0
:wait_backend
timeout /t 2 /nobreak >nul 2>&1
set /a RETRIES+=1
curl -s http://localhost:8001/health >nul 2>&1
if ERRORLEVEL 1 (
    if %RETRIES% GEQ 15 (
        echo   [WARN] Backend did not respond within 30 seconds.
        echo          Check %LOGDIR%\backend.log for errors.
        goto start_frontend
    )
    goto wait_backend
)
echo   [OK] Backend is running and healthy (http://localhost:8001).

REM ==================== INSTALL FRONTEND DEPS =================
:start_frontend
cd /d "%FRONTEND%"
if not exist "package.json" (
    echo   [ERROR] package.json not found in %FRONTEND%.
    pause
    exit /b 1
)
if not exist "node_modules" (
    echo   Installing frontend dependencies...
    call npm install > "%LOGDIR%\frontend-install.log" 2>&1
    if ERRORLEVEL 1 (
        echo   [ERROR] npm install failed. Check %LOGDIR%\frontend-install.log
        pause
        exit /b 1
    )
    echo   [OK] Frontend dependencies installed.
) else (
    echo   [OK] Frontend dependencies already installed.
)

REM ==================== START FRONTEND ========================
echo   Starting frontend on port 3000...
start "SREv4 Frontend" /B cmd /c "npm run dev > %LOGDIR%\frontend.log 2>&1"

REM ---- Wait for frontend to be ready (max 30 seconds) --------
set /a RETRIES=0
echo   Waiting for frontend to be ready...
:wait_frontend
timeout /t 2 /nobreak >nul 2>&1
set /a RETRIES+=1
curl -s http://localhost:3000 >nul 2>&1
if ERRORLEVEL 1 (
    if %RETRIES% GEQ 15 (
        echo   [WARN] Frontend did not respond within 30 seconds.
        echo          Check %LOGDIR%\frontend.log for errors.
        goto finish
    )
    goto wait_frontend
)
echo   [OK] Frontend is running (http://localhost:3000).

REM ==================== OPEN BROWSER ==========================
:finish
echo.
echo ================================================
echo   SREv4 is ready!
echo ================================================
echo.
echo   Backend:    http://localhost:8001
echo   Frontend:   http://localhost:3000
echo   API Docs:   http://localhost:8001/docs
echo   Logs:       %LOGDIR%
echo.
echo   Press Ctrl+C in the service windows to stop.
echo   Or run scripts/stop.bat to kill all services.
echo.
start http://localhost:3000

echo   Opening browser...
echo.
pause
endlocal
