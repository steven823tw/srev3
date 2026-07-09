@echo off
REM ============================================================
REM  SREv4 — Seed Initial Data (Windows)
REM  ------------------------------------------------------------
REM  Creates the bootstrap admin user and seeds RBAC permissions.
REM
REM  Safe to run multiple times (idempotent -- skips if already done).
REM
REM  All output is logged to logs\seed-YYYYMMDD-HHMMSS.log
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
set "LOGFILE=%LOGDIR%\seed-%DT%.log"

echo ============================================================ > "%LOGFILE%"
echo  SREv4 Seed Log -- %DATE% %TIME% >> "%LOGFILE%"
echo ============================================================ >> "%LOGFILE%"
echo. >> "%LOGFILE%"

echo.
echo ================================================
echo   SREv4 -- Seed Initial Data
echo ================================================
echo.

call :log STEP "Seed initiated"

REM ---- Check Python -------------------------------------------------------
call :log INFO "Checking Python installation..."
python --version >nul 2>&1
if ERRORLEVEL 1 (
    call :log ERROR "Python not found"
    pause
    exit /b 1
)
for /f "tokens=2 delims= " %%v in ('python --version') do set "PYVER=%%v"
call :log OK "Python %PYVER% found"

REM ---- Check virtual environment ------------------------------------------
call :log INFO "Checking virtual environment..."
if not exist "%VENV%\Scripts\activate.bat" (
    call :log ERROR "Virtual environment not found at %VENV%"
    echo         Run scripts\start-backend.bat first to create it.
    pause
    exit /b 1
)
call :log OK "Virtual environment found"

REM ---- Check database exists ----------------------------------------------
if not exist "%BACKEND%\data" (
    call :log INFO "data/ directory does not exist, creating..."
    mkdir "%BACKEND%\data"
)

cd /d "%BACKEND%"
call "%VENV%\Scripts\activate.bat"

REM ---- Run seed module (admin user + RBAC permissions) ---------------------
call :log INFO "Seeding admin user and RBAC permissions..."
if exist "app\seed\seed_admin.py" (
    call :run "seed_admin" python -m app.seed.seed_admin
    if ERRORLEVEL 1 (
        call :log WARN "Seed may have failed -- see log for details"
        echo          Check %LOGFILE% for details.
    ) else (
        call :log OK "Seed completed successfully"
    )
) else (
    call :log ERROR "app\seed\seed_admin.py not found!"
    echo           Cannot seed data without this module.
    pause
    exit /b 1
)

call :log STEP "Seed complete"

echo.
echo ================================================
echo   Seeding Complete
echo ================================================
echo.
echo   Default admin credentials:
echo     Username: admin
echo     Password: Admin@123
echo.
echo   Log file: %LOGFILE%
echo.
echo   To re-run this script at any time:
echo     scripts\seed.bat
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
