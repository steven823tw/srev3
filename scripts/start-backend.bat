@echo off
REM ============================================================
REM  SREv4 — Backend-Only Startup (Windows)
REM  ------------------------------------------------------------
REM  Creates venv, installs Python deps, runs migrations,
REM  and starts uvicorn on port 8001.
REM
REM  Usage:  double-click or run from cmd
REM ============================================================

setlocal EnableDelayedExpansion

set "SCRIPTDIR=%~dp0"
set "ROOT=%SCRIPTDIR%.."
set "BACKEND=%ROOT%\backend"
set "VENV=%BACKEND%\venv"
set "LOGDIR=%ROOT%\logs"

echo.
echo ================================================
echo   SREv4 — Starting Backend Only
echo ================================================
echo.

if not exist "%LOGDIR%" mkdir "%LOGDIR%"

REM ---- Check Python -------------------------------------------------------
python --version >nul 2>&1
if ERRORLEVEL 1 (
    echo [ERROR] Python not installed or not in PATH.
    pause
    exit /b 1
)
for /f "tokens=2 delims= " %%v in ('python --version') do echo [OK] Python %%v found.

REM ---- Check Node.js is NOT required, but warn if present ---------------

REM ---- Check port 8001 ----------------------------------------------------
netstat -ano | findstr ":8001 " | findstr "LISTENING" >nul 2>&1
if NOT ERRORLEVEL 1 (
    echo [WARN] Port 8001 is already in use.
    for /f "tokens=5" %%p in ('netstat -ano ^| findstr ":8001 " ^| findstr "LISTENING"') do (
        echo        PID: %%p
    )
    choice /C YN /M "Continue anyway"
    if ERRORLEVEL 2 exit /b 1
)

REM ---- Virtual environment ------------------------------------------------
echo.
if not exist "%VENV%\Scripts\activate.bat" (
    echo Creating virtual environment...
    python -m venv "%VENV%"
    if ERRORLEVEL 1 (
        echo [ERROR] Failed to create venv.
        pause
        exit /b 1
    )
    echo [OK] Virtual environment created.
) else (
    echo [OK] Virtual environment exists.
)

REM ---- Install dependencies ----------------------------------------------
echo.
echo Installing backend dependencies...
call "%VENV%\Scripts\activate.bat"
cd /d "%BACKEND%"
pip install --quiet -r requirements.txt
if ERRORLEVEL 1 (
    echo [ERROR] pip install failed.
    pause
    exit /b 1
)
echo [OK] Dependencies installed.

REM ---- Database migrations ------------------------------------------------
echo.
if exist "alembic\alembic.ini" (
    echo Running migrations...
    call "%VENV%\Scripts\activate.bat"
    alembic upgrade head
    if ERRORLEVEL 1 (
        echo [WARN] Migrations had issues.
    ) else (
        echo [OK] Migrations complete.
    )
) else (
    echo [SKIP] No alembic.ini found.
)

REM ---- Start backend ------------------------------------------------------
echo.
echo Starting backend on port 8001...
call "%VENV%\Scripts\activate.bat"
cd /d "%BACKEND%"
echo.
echo   Backend log: %LOGDIR%\backend.log
echo   Press Ctrl+C to stop.
echo.
uvicorn app.main:app --host 0.0.0.0 --port 8001 --reload
endlocal
