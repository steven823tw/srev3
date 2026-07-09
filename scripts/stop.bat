@echo off
REM ============================================================
REM  SREv4 — Stop All Services (Windows)
REM  ------------------------------------------------------------
REM  Kills any process listening on port 8001 (backend) or
REM  port 3000 (frontend). Finds PIDs via netstat, then uses
REM  taskkill to terminate them.
REM
REM  Usage:  double-click or run from cmd
REM ============================================================

setlocal EnableDelayedExpansion

echo.
echo ================================================
echo   SREv4 — Stopping All Services
echo ================================================
echo.

REM ---- Stop backend (port 8001) --------------------------------------------
echo Checking port 8001 (backend)...
set "FOUND=0"
for /f "tokens=5" %%p in ('netstat -ano ^| findstr ":8001 " ^| findstr "LISTENING"') do (
    for /f "tokens=1" %%t in ('tasklist /FI "PID eq %%p" ^| findstr /i "uvicorn python node"') do (
        echo   Stopping PID %%p -- %%t...
        taskkill /PID %%p /F >nul 2>&1
        echo   [OK] Stopped.
        set "FOUND=1"
    )
)
if "!FOUND!"=="0" (
    echo   [OK] No process found on port 8001.
)

REM ---- Stop frontend (port 3000) -------------------------------------------
echo.
echo Checking port 3000 (frontend)...
set "FOUND=0"
for /f "tokens=5" %%p in ('netstat -ano ^| findstr ":3000 " ^| findstr "LISTENING"') do (
    for /f "tokens=1" %%t in ('tasklist /FI "PID eq %%p" ^| findstr /i "node vite npm"') do (
        echo   Stopping PID %%p -- %%t...
        taskkill /PID %%p /F >nul 2>&1
        echo   [OK] Stopped.
        set "FOUND=1"
    )
)
if "!FOUND!"=="0" (
    echo   [OK] No process found on port 3000.
)

REM ---- Also kill any lingering uvicorn / vite by name ----------------------
echo.
echo Checking for lingering processes...
tasklist /FI "IMAGENAME eq uvicorn.exe" 2>NUL | find /I "uvicorn" >nul 2>&1
if NOT ERRORLEVEL 1 (
    echo   Killing uvicorn.exe...
    taskkill /IM uvicorn.exe /F >nul 2>&1
    echo   [OK] uvicorn killed.
)
tasklist /FI "IMAGENAME eq node.exe" 2>NUL | find /I "node" >nul 2>&1
if NOT ERRORLEVEL 1 (
    echo   Note: node.exe still running -- may be unrelated process.
)

echo.
echo ================================================
echo   All SREv4 services stopped.
echo ================================================
echo.
pause
endlocal
