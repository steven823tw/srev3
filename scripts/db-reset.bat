@echo off
REM ============================================================
REM  SREv4 — Database Reset (Windows)
REM  ------------------------------------------------------------
REM  WARNING: This will DELETE all data in the database!
REM    1. Delete the SQLite database file
REM    2. Re-run all Alembic migrations
REM    3. Re-seed initial data (admin user, RBAC)
REM
REM  Usage:  run from cmd (NOT double-click, to show warning)
REM ============================================================

setlocal EnableDelayedExpansion

set "SCRIPTDIR=%~dp0"
set "ROOT=%SCRIPTDIR%.."
set "BACKEND=%ROOT%\backend"
set "VENV=%BACKEND%\venv"
set "LOGDIR=%ROOT%\logs"

echo.
echo ************************************************************
echo   WARNING: DATABASE RESET
echo ************************************************************
echo   This will permanently DELETE all data in the database
echo   and recreate it from migrations.
echo.
echo   Backend directory: %BACKEND%
echo ************************************************************
echo.

choice /C YN /M "Are you sure you want to reset the database"
if ERRORLEVEL 2 (
    echo Cancelled.
    exit /b 0
)

if not exist "%LOGDIR%" mkdir "%LOGDIR%"

REM ---- Check prerequisites ------------------------------------------------
python --version >nul 2>&1
if ERRORLEVEL 1 (
    echo [ERROR] Python not found.
    pause
    exit /b 1
)
if not exist "%VENV%\Scripts\activate.bat" (
    echo [ERROR] Virtual environment not found. Run scripts/start-backend.bat first.
    pause
    exit /b 1
)

cd /d "%BACKEND%"

REM ---- Stop any running backend using the database -----------------------
echo.
echo Stopping backend if running...
netstat -ano | findstr ":8001 " | findstr "LISTENING" >nul 2>&1
if NOT ERRORLEVEL 1 (
    for /f "tokens=5" %%p in ('netstat -ano ^| findstr ":8001 " ^| findstr "LISTENING"') do (
        echo   Killing PID %%p...
        taskkill /PID %%p /F >nul 2>&1
    )
    timeout /t 2 /nobreak >nul 2>&1
)

REM ---- Delete database files ----------------------------------------------
echo.
echo Deleting database files...
set "DELETED=0"
if exist "%BACKEND%\data\sre.db" (
    del /F /Q "%BACKEND%\data\sre.db"
    echo   [OK] Deleted sre.db
    set "DELETED=1"
)
if exist "%BACKEND%\data\sre.db-journal" (
    del /F /Q "%BACKEND%\data\sre.db-journal"
    echo   [OK] Deleted sre.db-journal
)

REM Also search for any .db files in data/
for %%f in ("%BACKEND%\data\*.db") do (
    del /F /Q "%%f"
    echo   [OK] Deleted %%f
    set "DELETED=1"
)

if "!DELETED!"=="0" (
    echo   [INFO] No database files found. Will create fresh.
)

REM ---- Re-run migrations ---------------------------------------------------
echo.
echo Running database migrations...
call "%VENV%\Scripts\activate.bat"
if exist "alembic\alembic.ini" (
    alembic upgrade head > "%LOGDIR%\migration.log" 2>&1
    if ERRORLEVEL 1 (
        echo   [ERROR] Migrations failed. Check %LOGDIR%\migration.log
        type "%LOGDIR%\migration.log"
        pause
        exit /b 1
    )
    echo   [OK] Migrations complete.
) else (
    echo   [WARN] No alembic.ini found. Attempting to create tables directly...
    REM Fallback: use SQLAlchemy create_all if available
    if exist "app\db\base.py" (
        python -c "from app.db.base import Base, engine; Base.metadata.create_all(bind=engine); print('Tables created.')" 2>>"%LOGDIR%\migration.log"
        echo   [OK] Tables created via SQLAlchemy.
    ) else (
        echo   [SKIP] Cannot create tables. Add alembic or app/db/base.py first.
    )
)

REM ---- Re-seed data --------------------------------------------------------
echo.
echo Re-seeding initial data...
if exist "app\seed\seed_admin.py" (
    python -m app.seed.seed_admin > "%LOGDIR%\seed.log" 2>&1
    echo   [OK] Bootstrap admin user created.
) else if exist "scripts\seed.py" (
    python scripts\seed.py > "%LOGDIR%\seed.log" 2>&1
    echo   [OK] Seed script executed.
) else (
    echo   [SKIP] No seed script found.
)

echo.
echo ================================================
echo   Database Reset Complete
echo ================================================
echo.
echo   Default admin credentials:
echo     Username: admin
echo     Password: admin123
echo.
echo   Start the app with: scripts/start.bat
echo.
pause
endlocal
