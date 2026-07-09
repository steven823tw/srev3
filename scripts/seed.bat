@echo off
REM ============================================================
REM  SREv4 — Seed Initial Data (Windows)
REM  ------------------------------------------------------------
REM  Creates the bootstrap admin user and seeds RBAC permissions.
REM
REM  Safe to run multiple times (idempotent — skips if already done).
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
echo   SREv4 — Seed Initial Data
echo ================================================
echo.

if not exist "%LOGDIR%" mkdir "%LOGDIR%"

REM ---- Check Python -------------------------------------------------------
python --version >nul 2>&1
if ERRORLEVEL 1 (
    echo [ERROR] Python not found.
    pause
    exit /b 1
)

REM ---- Check virtual environment ------------------------------------------
if not exist "%VENV%\Scripts\activate.bat" (
    echo [ERROR] Virtual environment not found.
    echo         Run scripts/start-backend.bat first to create it.
    pause
    exit /b 1
)

REM ---- Check database exists ----------------------------------------------
if not exist "%BACKEND%\data" (
    echo [INFO] data/ directory does not exist. Creating...
    mkdir "%BACKEND%\data"
)

cd /d "%BACKEND%"
call "%VENV%\Scripts\activate.bat"

REM ---- Run seed module (admin user + RBAC permissions) ---------------------
echo.
echo Seeding admin user and RBAC permissions...
if exist "app\seed\seed_admin.py" (
    python -m app.seed.seed_admin
    if ERRORLEVEL 1 (
        echo   [WARN] Seed may have failed. Check output above.
    )
) else (
    echo   [ERROR] app\seed\seed_admin.py not found!
    echo           Cannot seed data without this module.
    pause
    exit /b 1
)

echo.
echo ================================================
echo   Seeding Complete
echo ================================================
echo.
echo   Default admin credentials:
echo     Username: admin
echo     Password: Admin@123
echo.
echo   To re-run this script at any time:
echo     scripts\seed.bat
echo.
pause
endlocal
