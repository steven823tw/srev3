@echo off
REM ============================================================
REM  SREv4 — Frontend-Only Startup (Windows)
REM  ------------------------------------------------------------
REM  Checks Node.js, installs npm deps, and starts Vite dev
REM  server on port 3000.
REM
REM  All output is logged to logs\frontend-start-YYYYMMDD-HHMMSS.log
REM
REM  Usage:  double-click or run from cmd
REM ============================================================

setlocal EnableDelayedExpansion

set "SCRIPTDIR=%~dp0"
set "ROOT=%SCRIPTDIR%.."
set "FRONTEND=%ROOT%\frontend"
set "LOGDIR=%ROOT%\logs"

if not exist "%LOGDIR%" mkdir "%LOGDIR%"

REM --- Generate timestamped log filename ---
for /f "tokens=2 delims==" %%I in ('wmic os get localdatetime /value 2^>nul') do set "DT=%%I"
set "DT=%DT:~0,8%-%DT:~8,6%"
set "LOGFILE=%LOGDIR%\frontend-start-%DT%.log"

echo ============================================================ > "%LOGFILE%"
echo  SREv4 Frontend Startup Log -- %DATE% %TIME% >> "%LOGFILE%"
echo ============================================================ >> "%LOGFILE%"
echo. >> "%LOGFILE%"

echo.
echo ================================================
echo   SREv4 -- Starting Frontend Only
echo ================================================
echo.

call :log STEP "Frontend startup initiated"

REM ---- Check Node.js -------------------------------------------------------
call :log INFO "Checking Node.js installation..."
node --version >nul 2>&1
if ERRORLEVEL 1 (
    call :log ERROR "Node.js not installed or not in PATH"
    echo         Download from https://nodejs.org/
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

REM ---- Check port 3000 -----------------------------------------------------
call :log INFO "Checking port 3000..."
netstat -ano | findstr ":3000 " | findstr "LISTENING" >nul 2>&1
if NOT ERRORLEVEL 1 (
    call :log WARN "Port 3000 already in use"
    for /f "tokens=5" %%p in ('netstat -ano ^| findstr ":3000 " ^| findstr "LISTENING"') do (
        call :log WARN "  PID %%p occupying port 3000"
    )
    choice /C YN /M "Continue anyway"
    if ERRORLEVEL 2 (
        call :log INFO "User chose to abort"
        exit /b 1
    )
    call :log INFO "User chose to continue despite port conflict"
)

cd /d "%FRONTEND%"

REM ---- Install dependencies if needed --------------------------------------
if not exist "node_modules" (
    call :log INFO "Installing frontend dependencies..."
    call :run "npm install" npm install
    if ERRORLEVEL 1 (
        call :log ERROR "npm install failed -- see log for details"
        echo          Check %LOGFILE% for details.
        pause
        exit /b 1
    )
    call :log OK "Dependencies installed"
) else (
    call :log OK "node_modules already exists"
)

REM ---- Start frontend ------------------------------------------------------
echo.
call :log STEP "Starting frontend on port 3000..."
echo   Log file: %LOGFILE%
echo   Press Ctrl+C to stop.
echo.

call :log INFO "Launching Vite dev server..."
npm run dev 2>&1 | powershell -Command "$input | ForEach-Object { Write-Host $_; Add-Content -Path '%LOGFILE%' -Value $_ }"

call :log INFO "Frontend process exited"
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
