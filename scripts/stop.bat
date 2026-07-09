@echo off
REM ============================================================
REM  SREv4 — Stop All Services (Windows)
REM  ------------------------------------------------------------
REM  Kills backend (port 8001) and frontend (port 3000) processes.
REM  Also cleans up launcher batch files.
REM
REM  Usage:  double-click or run from cmd
REM ============================================================

setlocal EnableDelayedExpansion

set "SCRIPTDIR=%~dp0"
set "ROOT=%SCRIPTDIR%.."
set "LOGDIR=%ROOT%\logs"

echo.
echo ================================================
echo   SREv4 — Stopping All Services
echo ================================================
echo.

REM ---- Stop backend (port 8001) --------------------------------------------
echo Checking port 8001 (backend)...
set "FOUND=0"
for /f "tokens=5" %%p in ('netstat -ano ^| findstr ":8001 " ^| findstr "LISTENING"') do (
    echo   Stopping PID %%p...
    taskkill /PID %%p /F >nul 2>&1
    set "FOUND=1"
)
if "!FOUND!"=="0" (
    echo   No process on port 8001.
) else (
    echo   Backend stopped.
)

REM ---- Stop frontend (port 3000) -------------------------------------------
echo.
echo Checking port 3000 (frontend)...
set "FOUND=0"
for /f "tokens=5" %%p in ('netstat -ano ^| findstr ":3000 " ^| findstr "LISTENING"') do (
    echo   Stopping PID %%p...
    taskkill /PID %%p /F >nul 2>&1
    set "FOUND=1"
)
if "!FOUND!"=="0" (
    echo   No process on port 3000.
) else (
    echo   Frontend stopped.
)

REM ---- Clean up launcher scripts -------------------------------------------
if exist "%LOGDIR%\launch-backend.bat" del /F /Q "%LOGDIR%\launch-backend.bat" >nul 2>&1
if exist "%LOGDIR%\launch-frontend.bat" del /F /Q "%LOGDIR%\launch-frontend.bat" >nul 2>&1

echo.
echo ================================================
echo   All SREv4 services stopped.
echo ================================================
echo.
pause
endlocal
