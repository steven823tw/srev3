@echo off
REM ============================================================
REM  SREv4 — Database Setup (Windows)
REM  ------------------------------------------------------------
REM  Creates tables and seeds admin user + RBAC permissions.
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

if not exist "%LOGDIR%" mkdir "%LOGDIR%"

for /f "tokens=2 delims==" %%I in ('wmic os get localdatetime /value 2^>nul') do set "DT=%%I"
set "DT=%DT:~0,8%-%DT:~8,6%"
set "LOGFILE=%LOGDIR%\db-setup-%DT%.log"

echo ============================================================ > "%LOGFILE%"
echo  SREv4 DB Setup -- %DATE% %TIME% >> "%LOGFILE%"
echo ============================================================ >> "%LOGFILE%"
echo. >> "%LOGFILE%"

echo.
echo ================================================
echo   SREv4 — Database Setup
echo ================================================
echo.

call :log STEP "Database setup initiated"

REM ---- Check Python -------------------------------------------------------
call :log INFO "Checking Python..."
python --version >nul 2>&1
if ERRORLEVEL 1 (
    call :log ERROR "Python not found"
    pause
    exit /b 1
)
for /f "tokens=2 delims= " %%v in ('python --version') do set "PYVER=%%v"
call :log OK "Python %PYVER% found"

REM ---- Check venv ----------------------------------------------------------
if not exist "%VENV%\Scripts\activate.bat" (
    call :log ERROR "Virtual environment not found at %VENV%"
    echo         Run scripts\start-backend.bat first to create it.
    pause
    exit /b 1
)
call :log OK "Virtual environment found"

REM ---- Create data dir if missing ------------------------------------------
if not exist "%BACKEND%\data" (
    mkdir "%BACKEND%\data"
    call :log INFO "Created data/ directory"
)

cd /d "%BACKEND%"
call "%VENV%\Scripts\activate.bat"

REM ---- Run migrations ------------------------------------------------------
call :log INFO "Running database migrations..."
if exist "alembic.ini" (
    call :run "alembic upgrade" alembic upgrade head
    if ERRORLEVEL 1 (
        call :log WARN "Migrations had issues"
    ) else (
        call :log OK "Migrations complete"
    )
) else (
    call :log INFO "No alembic.ini found, tables will be created by seed"
)

REM ---- Seed data -----------------------------------------------------------
call :log INFO "Seeding admin user and RBAC permissions..."
if exist "app\seed\seed_admin.py" (
    call :run "seed_admin" python -m app.seed.seed_admin
    if ERRORLEVEL 1 (
        call :log WARN "Seed had issues"
    ) else (
        call :log OK "Seed complete"
    )
) else (
    call :log ERROR "app\seed\seed_admin.py not found"
    pause
    exit /b 1
)

call :log STEP "Database setup complete"

echo.
echo ================================================
echo   Database Setup Complete
echo ================================================
echo.
echo   Admin: admin / Admin@123
echo   Log:   %LOGFILE%
echo.
pause
endlocal
goto :eof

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
