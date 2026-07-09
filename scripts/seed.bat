@echo off
REM ============================================================
REM  SREv4 — Seed Initial Data (Windows)
REM  ------------------------------------------------------------
REM  Creates the bootstrap admin user, seeds RBAC permissions,
REM  and optionally inserts a demo platform.
REM
REM  Safe to run multiple times (idempotent).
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

REM ---- Run seed_admin module ----------------------------------------------
echo.
echo [1/3] Creating bootstrap admin user...
if exist "app\seed\seed_admin.py" (
    python -m app.seed.seed_admin
    if ERRORLEVEL 1 (
        echo   [WARN] seed_admin may have failed (user may already exist).
    ) else (
        echo   [OK] Bootstrap admin created.
    )
) else if exist "scripts\seed.py" (
    python scripts\seed.py --admin-only
    echo   [OK] Admin seeding complete.
) else (
    echo   [SKIP] No seed_admin module found at app/seed/seed_admin.py.
    echo          Create app/seed/seed_admin.py to enable admin seeding.
)

REM ---- Run RBAC permission seeding ----------------------------------------
echo.
echo [2/3] Seeding RBAC permissions...
if exist "app\seed\seed_rbac.py" (
    python -m app.seed.seed_rbac
    if ERRORLEVEL 1 (
        echo   [WARN] RBAC seeding may have failed.
    ) else (
        echo   [OK] RBAC permissions seeded.
    )
) else if exist "scripts\seed_rbac.py" (
    python scripts\seed_rbac.py
    echo   [OK] RBAC seeding complete.
) else (
    echo   [SKIP] No RBAC seed module found.
)

REM ---- Optional demo platform ---------------------------------------------
echo.
echo [3/3] Create demo platform? (optional)
choice /C YN /M "Insert demo platform"
if ERRORLEVEL 2 goto skip_demo
if ERRORLEVEL 1 (
    if exist "app\seed\seed_demo.py" (
        python -m app.seed.seed_demo
        echo   [OK] Demo platform created.
    ) else (
        echo   [SKIP] No demo seed module found.
    )
)

:skip_demo
echo.
echo ================================================
echo   Seeding Complete
echo ================================================
echo.
echo   Default admin credentials:
echo     Username: admin
echo     Password: admin123   (change on first login!)
echo.
echo   To re-run this script at any time:
echo     scripts/seed.bat
echo.
pause
endlocal
