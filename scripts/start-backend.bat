@echo off
REM ============================================================
REM  SREv4 — Backend-Only Startup (Windows)
REM  ------------------------------------------------------------
REM  Creates venv, installs Python deps, runs migrations,
REM  and starts uvicorn on port 8001.
REM
REM  All output is logged to logs\backend-start-YYYYMMDD-HHMMSS.log
REM
REM  Usage:  double-click or run from cmd
REM ============================================================

setlocal EnableDelayedExpansion

set "SCRIPTDIR=%~dp0"
set "ROOT=%SCRIPTDIR%.."
set "BACKEND=%ROOT%\backend"
set "VENV=%BACKEND%\venv"
set "LOGDIR=%ROOT%\logs"

if not exist "%LOGDIR%" mkdir "%LOGDIR%"

REM --- Generate timestamped log filename ---
for /f "tokens=2 delims==" %%I in ('wmic os get localdatetime /value 2^>nul') do set "DT=%%I"
set "DT=%DT:~0,8%-%DT:~8,6%"
set "LOGFILE=%LOGDIR%\backend-start-%DT%.log"

echo ============================================================ > "%LOGFILE%"
echo  SREv4 Backend Startup Log -- %DATE% %TIME% >> "%LOGFILE%"
echo ============================================================ >> "%LOGFILE%"
echo. >> "%LOGFILE%"

echo.
echo ================================================
echo   SREv4 -- Starting Backend Only
echo ================================================
echo.

call :log STEP "Backend startup initiated"

REM ---- Check Python -------------------------------------------------------
call :log INFO "Checking Python installation..."
python --version >nul 2>&1
if ERRORLEVEL 1 (
    call :log ERROR "Python not installed or not in PATH"
    pause
    exit /b 1
)
for /f "tokens=2 delims= " %%v in ('python --version') do set "PYVER=%%v"
call :log OK "Python %PYVER% found"

REM ---- Check port 8001 ----------------------------------------------------
call :log INFO "Checking port 8001..."
netstat -ano | findstr ":8001 " | findstr "LISTENING" >nul 2>&1
if NOT ERRORLEVEL 1 (
    call :log WARN "Port 8001 is already in use"
    for /f "tokens=5" %%p in ('netstat -ano ^| findstr ":8001 " ^| findstr "LISTENING"') do (
        call :log WARN "  PID %%p occupying port 8001"
    )
    choice /C YN /M "Continue anyway"
    if ERRORLEVEL 2 (
        call :log INFO "User chose to abort"
        exit /b 1
    )
    call :log INFO "User chose to continue despite port conflict"
)

REM ---- Virtual environment ------------------------------------------------
echo.
call :log INFO "Setting up Python virtual environment..."
if not exist "%VENV%\Scripts\activate.bat" (
    call :log INFO "Creating venv at %VENV%..."
    call :run "Create venv" python -m venv "%VENV%"
    if ERRORLEVEL 1 (
        call :log ERROR "Failed to create venv"
        echo          Check %LOGFILE% for details.
        pause
        exit /b 1
    )
    call :log OK "Virtual environment created"
) else (
    call :log OK "Virtual environment exists"
)

REM ---- Install dependencies ----------------------------------------------
call :log INFO "Installing backend dependencies..."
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
call :log OK "Dependencies installed"

REM ---- Database migrations ------------------------------------------------
echo.
call :log INFO "Running database migrations..."
if exist "alembic.ini" (
    call "%VENV%\Scripts\activate.bat"
    call :run "alembic upgrade" alembic upgrade head
    if ERRORLEVEL 1 (
        call :log WARN "Migrations had issues -- see log for details"
    ) else (
        call :log OK "Migrations complete"
    )
) else (
    call :log INFO "No alembic.ini found, skipping migrations"
)

REM ---- Start backend ------------------------------------------------------
echo.
call :log STEP "Starting backend on port 8001..."
call "%VENV%\Scripts\activate.bat"
cd /d "%BACKEND%"
echo.
echo   Log file: %LOGFILE%
echo   Backend output: %LOGDIR%\backend.log
echo   Press Ctrl+C to stop.
echo.

call :log INFO "Launching uvicorn..."
uvicorn app.main:app --host 0.0.0.0 --port 8001 --reload 2>&1 | powershell -Command "$input | ForEach-Object { Write-Host $_; Add-Content -Path '%LOGFILE%' -Value $_ }"

call :log INFO "Backend process exited"
endlocal
goto :eof

REM ============================================================
REM  SUBROUTINES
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
