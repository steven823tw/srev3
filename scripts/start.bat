@echo off
REM ============================================================
REM  SREv4 One-Click Startup Script (Windows)
REM  ------------------------------------------------------------
REM  Starts backend (FastAPI :8001) and frontend (Vite :3000),
REM  runs migrations, seeds data, then opens the browser.
REM
REM  All output is logged to logs\start-YYYYMMDD-HHMMSS.log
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

REM --- Create logs directory if missing ---
if not exist "%LOGDIR%" mkdir "%LOGDIR%"

REM --- Generate timestamped log filename ---
for /f "tokens=2 delims==" %%I in ('wmic os get localdatetime /value 2^>nul') do set "DT=%%I"
set "DT=%DT:~0,8%-%DT:~8,6%"
set "LOGFILE=%LOGDIR%\start-%DT%.log"

REM --- Initialize log file ---
echo ============================================================ > "%LOGFILE%"
echo  SREv4 Startup Log -- %DATE% %TIME% >> "%LOGFILE%"
echo ============================================================ >> "%LOGFILE%"
echo. >> "%LOGFILE%"

echo.
echo ================================================
echo   SREv4 -- Starting All Services
echo ================================================
echo.

call :log STEP "Startup initiated"

REM ==================== CHECK PYTHON =========================
call :log INFO "[1/8] Checking Python installation..."
python --version >nul 2>&1
if ERRORLEVEL 1 (
    call :log ERROR "Python is not installed or not in PATH"
    echo          Download from https://www.python.org/downloads/
    echo          Make sure to check "Add Python to PATH" during install.
    pause
    exit /b 1
)
for /f "tokens=2 delims= " %%v in ('python --version') do set "PYVER=%%v"
call :log OK "Python %PYVER% found"

REM Extract major.minor for a basic version check
for /f "tokens=1,2 delims=." %%a in ("%PYVER%") do (
    set /a PY_MAJOR=%%a
    set /a PY_MINOR=%%b
)
if %PY_MAJOR% LSS 3 (
    call :log ERROR "Python 3.10+ required, found %PYVER%"
    pause
    exit /b 1
)
if %PY_MAJOR% EQU 3 if %PY_MINOR% LSS 10 (
    call :log ERROR "Python 3.10+ required, found %PYVER%"
    pause
    exit /b 1
)

REM ==================== CHECK NODE.JS =========================
call :log INFO "[2/8] Checking Node.js installation..."
node --version >nul 2>&1
if ERRORLEVEL 1 (
    call :log ERROR "Node.js is not installed or not in PATH"
    echo          Download from https://nodejs.org/ - LTS recommended
    pause
    exit /b 1
)
for /f "tokens=1 delims=v" %%v in ('node --version') do set "NODEVER=%%v"
call :log OK "Node.js %NODEVER% found"

for /f "tokens=1 delims=." %%a in ("%NODEVER%") do set /a NODE_MAJOR=%%a
if %NODE_MAJOR% LSS 18 (
    call :log ERROR "Node.js 18+ required, found %NODEVER%"
    pause
    exit /b 1
)

REM ==================== PORT CONFLICT CHECK ===================
call :log INFO "[3/8] Checking port availability..."
set "PORT_CONFLICT=0"
netstat -ano | findstr ":8001 " | findstr "LISTENING" >nul 2>&1
if NOT ERRORLEVEL 1 (
    call :log WARN "Port 8001 is already in use"
    for /f "tokens=5" %%p in ('netstat -ano ^| findstr ":8001 " ^| findstr "LISTENING"') do (
        call :log WARN "  PID %%p occupying port 8001"
    )
    set "PORT_CONFLICT=1"
)
netstat -ano | findstr ":3000 " | findstr "LISTENING" >nul 2>&1
if NOT ERRORLEVEL 1 (
    call :log WARN "Port 3000 is already in use"
    for /f "tokens=5" %%p in ('netstat -ano ^| findstr ":3000 " ^| findstr "LISTENING"') do (
        call :log WARN "  PID %%p occupying port 3000"
    )
    set "PORT_CONFLICT=1"
)
if "%PORT_CONFLICT%"=="1" (
    choice /C YN /M "Continue anyway"
    if ERRORLEVEL 2 (
        call :log INFO "User chose to abort due to port conflict"
        exit /b 1
    )
    call :log INFO "User chose to continue despite port conflict"
) else (
    call :log OK "Ports 8001 and 3000 are available"
)

REM ==================== VIRTUAL ENVIRONMENT ===================
echo.
call :log INFO "[4/8] Setting up Python virtual environment..."
if not exist "%VENV%\Scripts\activate.bat" (
    call :log INFO "Creating venv at %VENV%..."
    call :run "Create venv" python -m venv "%VENV%"
    if ERRORLEVEL 1 (
        call :log ERROR "Failed to create virtual environment"
        echo          Check %LOGFILE% for details.
        pause
        exit /b 1
    )
    call :log OK "Virtual environment created"
) else (
    call :log OK "Virtual environment already exists"
)

REM ==================== BACKEND DEPENDENCIES ==================
call :log INFO "[5/8] Installing backend dependencies..."
call "%VENV%\Scripts\activate.bat"
cd /d "%BACKEND%"
if not exist "requirements.txt" (
    call :log ERROR "requirements.txt not found in %BACKEND%"
    pause
    exit /b 1
)
call :run "pip install" pip install --quiet -r requirements.txt
if ERRORLEVEL 1 (
    call :log ERROR "pip install failed -- see log for details"
    echo          Check %LOGFILE% for details.
    pause
    exit /b 1
)
call :log OK "Backend dependencies installed"

REM ==================== DATABASE MIGRATIONS ===================
call :log INFO "[6/8] Running database migrations..."
cd /d "%BACKEND%"
if exist "alembic.ini" (
    call "%VENV%\Scripts\activate.bat"
    call :run "alembic upgrade" alembic upgrade head
    if ERRORLEVEL 1 (
        call :log WARN "Migrations had issues -- see log for details"
    ) else (
        call :log OK "Database migrations complete"
    )
) else (
    call :log INFO "No alembic.ini found, skipping migrations"
)

REM ==================== SEED INITIAL DATA =====================
call :log INFO "[7/8] Seeding initial data..."
call "%VENV%\Scripts\activate.bat"
cd /d "%BACKEND%"
if exist "app\seed\seed_admin.py" (
    call :run "seed_admin" python -m app.seed.seed_admin
    if ERRORLEVEL 1 (
        call :log WARN "Seed step had issues -- see log for details"
    ) else (
        call :log OK "Initial data seeded -- admin user + RBAC permissions"
    )
) else (
    call :log WARN "app\seed\seed_admin.py not found, skipping"
    echo          Run scripts\seed.bat manually to create admin user.
)

REM ==================== START BACKEND ========================
echo.
call :log STEP "[8/8] Starting services..."
echo.
call :log INFO "Starting backend on port 8001..."

REM --- Write detached launcher scripts ---
> "%LOGDIR%\launch-backend.bat" (
    echo @echo off
    echo cd /d "%BACKEND%"
    echo call "%VENV%\Scripts\activate.bat"
    echo uvicorn app.main:app --host 0.0.0.0 --port 8001 --reload ^> "%LOGDIR%\backend.log" 2^>^&1
)
> "%LOGDIR%\launch-frontend.bat" (
    echo @echo off
    echo cd /d "%FRONTEND%"
    echo node "node_modules\vite\bin\vite.js" --port 3000 --host 0.0.0.0 ^> "%LOGDIR%\frontend.log" 2^>^&1
)

REM --- Start via wmic (fully detached from parent console) ---
wmic process call create 'cmd.exe /c "%LOGDIR%\launch-backend.bat"' >nul 2>&1
call :log OK "Backend launcher started"

REM ---- Wait for backend to be ready (max 30 seconds) ---------
call :log INFO "Waiting for backend to respond..."
set /a RETRIES=0
:wait_backend
timeout /t 2 /nobreak >nul 2>&1
set /a RETRIES+=1
curl -s http://localhost:8001/health >nul 2>&1
if ERRORLEVEL 1 (
    if %RETRIES% GEQ 15 (
        call :log ERROR "Backend did not respond within 30 seconds"
        echo          Check %LOGDIR%\backend.log for errors.
        echo          Last 20 lines of backend log:
        echo          ---
        powershell -Command "Get-Content '%LOGDIR%\backend.log' -Tail 20 2>nul" 2>nul
        echo          ---
        goto start_frontend
    )
    goto wait_backend
)
call :log OK "Backend is running and healthy -- http://localhost:8001"

REM ==================== INSTALL FRONTEND DEPS =================
:start_frontend
cd /d "%FRONTEND%"
if not exist "package.json" (
    call :log ERROR "package.json not found in %FRONTEND%"
    pause
    exit /b 1
)
if not exist "node_modules" (
    call :log INFO "Installing frontend dependencies..."
    call :run "npm install" npm install
    if ERRORLEVEL 1 (
        call :log ERROR "npm install failed -- see log for details"
        echo          Check %LOGFILE% for details.
        pause
        exit /b 1
    )
    call :log OK "Frontend dependencies installed"
) else (
    call :log OK "Frontend dependencies already installed"
)

REM ==================== START FRONTEND ========================
call :log INFO "Starting frontend on port 3000..."
wmic process call create 'cmd.exe /c "%LOGDIR%\launch-frontend.bat"' >nul 2>&1
call :log OK "Frontend launcher started"

REM ---- Wait for frontend to be ready (max 30 seconds) --------
set /a RETRIES=0
call :log INFO "Waiting for frontend to respond..."
:wait_frontend
timeout /t 2 /nobreak >nul 2>&1
set /a RETRIES+=1
curl -s http://localhost:3000 >nul 2>&1
if ERRORLEVEL 1 (
    if %RETRIES% GEQ 15 (
        call :log ERROR "Frontend did not respond within 30 seconds"
        echo          Check %LOGDIR%\frontend.log for errors.
        echo          Last 20 lines of frontend log:
        echo          ---
        powershell -Command "Get-Content '%LOGDIR%\frontend.log' -Tail 20 2>nul" 2>nul
        echo          ---
        goto finish
    )
    goto wait_frontend
)
call :log OK "Frontend is running -- http://localhost:3000"

REM ==================== SUMMARY ===============================
:finish
call :log STEP "Startup complete"

echo.
echo ================================================
echo   SREv4 is ready!
echo ================================================
echo.
echo   Backend:    http://localhost:8001
echo   Frontend:   http://localhost:3000
echo   API Docs:   http://localhost:8001/docs
echo.
echo   Logs:       %LOGFILE%
echo               %LOGDIR%\backend.log
echo               %LOGDIR%\frontend.log
echo.
echo   Press Ctrl+C in the service windows to stop.
echo   Or run scripts\stop.bat to kill all services.
echo.

REM --- Write summary to log ---
echo. >> "%LOGFILE%"
echo ============================================================ >> "%LOGFILE%"
echo  Startup Summary >> "%LOGFILE%"
echo ============================================================ >> "%LOGFILE%"
echo   Backend:    http://localhost:8001 >> "%LOGFILE%"
echo   Frontend:   http://localhost:3000 >> "%LOGFILE%"
echo   API Docs:   http://localhost:8001/docs >> "%LOGFILE%"
echo   Backend log:   %LOGDIR%\backend.log >> "%LOGFILE%"
echo   Frontend log:  %LOGDIR%\frontend.log >> "%LOGFILE%"
echo ============================================================ >> "%LOGFILE%"

start http://localhost:3000
echo   Opening browser...
echo.
pause
endlocal
goto :eof

REM ============================================================
REM  SUBROUTINES (must be at end of file)
REM ============================================================

:log
set "_LEVEL=%~1"
set "_MSG=%~2"
set "_TS=%DATE% %TIME%"
echo   [%_LEVEL%] %_MSG%
echo [%_TS%] [%_LEVEL%] %_MSG% >> "%LOGFILE%"
goto :eof

:run
set "_DESC=%~1"
shift
set "_CMD="
:run_args
if "%~1"=="" goto :run_exec
set "_CMD=!_CMD! %~1"
shift
goto :run_args
:run_exec
set "_TS=%DATE% %TIME%"
echo [%_TS%] [EXEC]!_CMD! >> "%LOGFILE%"
call !_CMD! >> "%LOGFILE%" 2>&1
set "_RC=!ERRORLEVEL!"
if !_RC! NEQ 0 (
    echo [%_TS%] [FAIL] exit code !_RC! >> "%LOGFILE%"
) else (
    echo [%_TS%] [DONE] success >> "%LOGFILE%"
)
goto :eof
