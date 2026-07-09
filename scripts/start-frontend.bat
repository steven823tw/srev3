@echo off
REM ============================================================
REM  SREv4 — Frontend-Only Startup (Windows)
REM  ------------------------------------------------------------
REM  Checks Node.js, installs npm deps, and starts Vite dev
REM  server on port 3000.
REM
REM  Usage:  double-click or run from cmd
REM ============================================================

setlocal EnableDelayedExpansion

set "SCRIPTDIR=%~dp0"
set "ROOT=%SCRIPTDIR%.."
set "FRONTEND=%ROOT%\frontend"
set "LOGDIR=%ROOT%\logs"

echo.
echo ================================================
echo   SREv4 — Starting Frontend Only
echo ================================================
echo.

if not exist "%LOGDIR%" mkdir "%LOGDIR%"

REM ---- Check Node.js -------------------------------------------------------
node --version >nul 2>&1
if ERRORLEVEL 1 (
    echo [ERROR] Node.js not installed or not in PATH.
    echo         Download from https://nodejs.org/
    pause
    exit /b 1
)
for /f "tokens=1 delims=v" %%v in ('node --version') do set "NODEVER=%%v"
echo [OK] Node.js %NODEVER% found.

for /f "tokens=1 delims=." %%a in ("%NODEVER%") do set /a NODE_MAJOR=%%a
if %NODE_MAJOR% LSS 18 (
    echo [ERROR] Node.js 18+ required. Found %NODEVER%.
    pause
    exit /b 1
)

REM ---- Check port 3000 -----------------------------------------------------
netstat -ano | findstr ":3000 " | findstr "LISTENING" >nul 2>&1
if NOT ERRORLEVEL 1 (
    echo [WARN] Port 3000 already in use.
    for /f "tokens=5" %%p in ('netstat -ano ^| findstr ":3000 " ^| findstr "LISTENING"') do (
        echo        PID: %%p
    )
    choice /C YN /M "Continue anyway"
    if ERRORLEVEL 2 exit /b 1
)

cd /d "%FRONTEND%"

REM ---- Install dependencies if needed --------------------------------------
if not exist "node_modules" (
    echo.
    echo Installing frontend dependencies...
    call npm install
    if ERRORLEVEL 1 (
        echo [ERROR] npm install failed.
        pause
        exit /b 1
    )
    echo [OK] Dependencies installed.
) else (
    echo [OK] node_modules already exists.
)

REM ---- Start frontend ------------------------------------------------------
echo.
echo Starting frontend on port 3000...
echo   Press Ctrl+C to stop.
echo.
npm run dev
endlocal
