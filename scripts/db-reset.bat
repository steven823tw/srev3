@echo off
REM ============================================================
REM  SREv4 — Database Reset (Windows)
REM  ------------------------------------------------------------
REM  WARNING: This will DELETE all data in the database!
REM    1. Delete the SQLite database file
REM    2. Re-run all Alembic migrations
REM    3. Re-seed initial data (admin user, RBAC)
REM
REM  All output is logged to logs\db-reset-YYYYMMDD-HHMMSS.log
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

REM --- Generate timestamped log filename ---
for /f "tokens=2 delims==" %%I in ('wmic os get localdatetime /value 2^>nul') do set "DT=%%I"
set "DT=%DT:~0,8%-%DT:~8,6%"
set "LOGFILE=%LOGDIR%\db-reset-%DT%.log"

echo ============================================================ > "%LOGFILE%"
echo  SREv4 DB Reset Log -- %DATE% %TIME% >> "%LOGFILE%"
echo ============================================================ >> "%LOGFILE%"
echo. >> "%LOGFILE%"

call :log STEP "Database reset initiated"

REM ---- Check prerequisites ------------------------------------------------
call :log INFO "Checking prerequisites..."
python --version >nul 2>&1
if ERRORLEVEL 1 (
    call :log ERROR "Python not found"
    pause
    exit /b 1
)
for /f "tokens=2 delims= " %%v in ('python --version') do set "PYVER=%%v"
call :log OK "Python %PYVER% found"

if not exist "%VENV%\Scripts\activate.bat" (
    call :log ERROR "Virtual environment not found at %VENV%"
    echo         Run scripts\start-backend.bat first.
    pause
    exit /b 1
)
call :log OK "Virtual environment found"

cd /d "%BACKEND%"

REM ---- Stop any running backend using the database -----------------------
call :log INFO "Checking for running backend on port 8001..."
netstat -ano | findstr ":8001 " | findstr "LISTENING" >nul 2>&1
if NOT ERRORLEVEL 1 (
    for /f "tokens=5" %%p in ('netstat -ano ^| findstr ":8001 " ^| findstr "LISTENING"') do (
        call :log INFO "Killing backend PID %%p..."
        taskkill /PID %%p /F >> "%LOGFILE%" 2>&1
    )
    timeout /t 2 /nobreak >nul 2>&1
    call :log OK "Backend stopped"
) else (
    call :log INFO "No backend running on port 8001"
)

REM ---- Delete database files ----------------------------------------------
call :log INFO "Deleting database files..."
set "DELETED=0"
if exist "%BACKEND%\data\sre.db" (
    del /F /Q "%BACKEND%\data\sre.db"
    call :log OK "Deleted sre.db"
    set "DELETED=1"
)
if exist "%BACKEND%\data\sre.db-journal" (
    del /F /Q "%BACKEND%\data\sre.db-journal"
    call :log OK "Deleted sre.db-journal"
)

REM Also search for any .db files in data/
for %%f in ("%BACKEND%\data\*.db") do (
    del /F /Q "%%f"
    call :log OK "Deleted %%f"
    set "DELETED=1"
)

if "!DELETED!"=="0" (
    call :log INFO "No database files found, will create fresh"
)

REM ---- Re-run migrations ---------------------------------------------------
call :log INFO "Running database migrations..."
call "%VENV%\Scripts\activate.bat"
if exist "alembic.ini" (
    call :run "alembic upgrade" alembic upgrade head
    if ERRORLEVEL 1 (
        call :log ERROR "Migrations failed -- see log for details"
        echo          Check %LOGFILE% for details.
        pause
        exit /b 1
    )
    call :log OK "Migrations complete"
) else (
    call :log WARN "No alembic.ini found, attempting to create tables directly..."
    REM Fallback: use SQLAlchemy create_all if available
    if exist "app\db\base.py" (
        call :run "SQLAlchemy create_all" python -c "from app.db.base import Base, engine; Base.metadata.create_all(bind=engine); print('Tables created.')"
        call :log OK "Tables created via SQLAlchemy"
    ) else (
        call :log WARN "Cannot create tables -- add alembic or app/db/base.py"
    )
)

REM ---- Re-seed data --------------------------------------------------------
call :log INFO "Re-seeding initial data..."
if exist "app\seed\seed_admin.py" (
    call :run "seed_admin" python -m app.seed.seed_admin
    if ERRORLEVEL 1 (
        call :log WARN "Seed had issues -- see log for details"
    ) else (
        call :log OK "Admin user and RBAC permissions seeded"
    )
) else (
    call :log WARN "app\seed\seed_admin.py not found"
)

call :log STEP "Database reset complete"

echo.
echo ================================================
echo   Database Reset Complete
echo ================================================
echo.
echo   Default admin credentials:
echo     Username: admin
echo     Password: Admin@123
echo.
echo   Log file: %LOGFILE%
echo.
echo   Start the app with: scripts\start.bat
echo.
pause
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
