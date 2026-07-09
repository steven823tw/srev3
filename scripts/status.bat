@echo off
REM ============================================================
REM  SREv4 — Service Status Check (Windows)
REM  ------------------------------------------------------------
REM  Checks whether backend and frontend services are running
REM  by inspecting ports 8001 and 3000, and testing the API
REM  health endpoint.
REM
REM  Usage:  double-click or run from cmd
REM ============================================================

setlocal EnableDelayedExpansion

set "BACKEND_PORT=8001"
set "FRONTEND_PORT=3000"

echo.
echo ================================================
echo   SREv4 — Service Status
echo ================================================
echo.

REM ==================== BACKEND STATUS ====================================
echo --- Backend (port %BACKEND_PORT%) ---
set "BE_STATUS=DOWN"
set "BE_PID=N/A"
set "BE_NAME=N/A"

for /f "tokens=5" %%p in ('netstat -ano ^| findstr ":%BACKEND_PORT% " ^| findstr "LISTENING"') do (
    set "BE_PID=%%p"
    set "BE_STATUS=UP"
    for /f "tokens=1" %%t in ('tasklist /FI "PID eq %%p" ^| findstr /v "Image" ^| findstr /v "==="') do (
        set "BE_NAME=%%t"
    )
)

if "!BE_STATUS!"=="UP" (
    echo   Status:     RUNNING
    echo   PID:        !BE_PID!
    echo   Process:    !BE_NAME!
) else (
    echo   Status:     STOPPED
    echo   PID:        --
    echo   Process:    --
)

REM ---- Test health endpoint if backend is up ---------------------------
if "!BE_STATUS!"=="UP" (
    for /f %%h in ('curl -s -o nul -w "%%{http_code}" http://localhost:%BACKEND_PORT%/health 2^>nul') do set "HTTP_CODE=%%h"
    if "!HTTP_CODE!"=="200" (
        echo   Health:      OK -- http://localhost:%BACKEND_PORT%/health
    ) else (
        echo   Health:      HTTP !HTTP_CODE! at /health endpoint
    )
    echo   URL:        http://localhost:%BACKEND_PORT%
    echo   API Docs:   http://localhost:%BACKEND_PORT%/docs
)

echo.

REM ==================== FRONTEND STATUS ==================================
echo --- Frontend (port %FRONTEND_PORT%) ---
set "FE_STATUS=DOWN"
set "FE_PID=N/A"
set "FE_NAME=N/A"

for /f "tokens=5" %%p in ('netstat -ano ^| findstr ":%FRONTEND_PORT% " ^| findstr "LISTENING"') do (
    set "FE_PID=%%p"
    set "FE_STATUS=UP"
    for /f "tokens=1" %%t in ('tasklist /FI "PID eq %%p" ^| findstr /v "Image" ^| findstr /v "==="') do (
        set "FE_NAME=%%t"
    )
)

if "!FE_STATUS!"=="UP" (
    echo   Status:     RUNNING
    echo   PID:        !FE_PID!
    echo   Process:    !FE_NAME!

    REM Test if frontend responds
    curl -s -o nul -w "%%{http_code}" http://localhost:%FRONTEND_PORT% > nul 2>&1
    if NOT ERRORLEVEL 1 (
        echo   URL:        http://localhost:%FRONTEND_PORT%
    ) else (
        echo   URL:        http://localhost:%FRONTEND_PORT% -- not responding
    )
) else (
    echo   Status:     STOPPED
    echo   PID:        --
    echo   Process:    --
)

echo.

REM ==================== QUICK SUMMARY ====================================
echo ================================================
if "!BE_STATUS!"=="UP" (
    if "!FE_STATUS!"=="UP" (
        echo   All services RUNNING.
    ) else (
        echo   Backend RUNNING, Frontend STOPPED.
    )
) else (
    if "!FE_STATUS!"=="UP" (
        echo   Backend STOPPED, Frontend RUNNING.
    ) else (
        echo   All services STOPPED.
    )
)
echo ================================================
echo.

REM ==================== HELPFUL COMMANDS ================================
echo Quick commands:
echo   Start all:      scripts\start.bat
echo   Stop all:       scripts\stop.bat
echo   Backend only:   scripts\start-backend.bat
echo   Frontend only:  scripts\start-frontend.bat
echo   Seed data:      scripts\seed.bat
echo   Reset DB:       scripts\db-reset.bat
echo.

pause
endlocal
