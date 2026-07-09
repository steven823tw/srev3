@echo off
REM ============================================================
REM  SREv4 — Start Frontend (Windows)
REM  ------------------------------------------------------------
REM  Installs npm deps, starts Vite on port 3000.
REM  Process runs detached (survives when this window closes).
REM
REM  Usage:  double-click or run from cmd
REM ============================================================

setlocal EnableDelayedExpansion

set "SCRIPTDIR=%~dp0"
set "ROOT=%SCRIPTDIR%.."
set "FRONTEND=%ROOT%\frontend"
set "LOGDIR=%ROOT%\logs"

if not exist "%LOGDIR%" mkdir "%LOGDIR%"

for /f "tokens=2 delims==" %%I in ('wmic os get localdatetime /value 2^>nul') do set "DT=%%I"
set "DT=%DT:~0,8%-%DT:~8,6%"
set "LOGFILE=%LOGDIR%\frontend-start-%DT%.log"

echo ============================================================ > "%LOGFILE%"
echo  SREv4 Frontend Startup -- %DATE% %TIME% >> "%LOGFILE%"
echo ============================================================ >> "%LOGFILE%"
echo. >> "%LOGFILE%"

echo.
echo ================================================
echo   SREv4 — Start Frontend
echo ================================================
echo.

call :log STEP "Frontend startup initiated"

REM ---- Check Node.js -------------------------------------------------------
call :log INFO "Checking Node.js..."
node --version >nul 2>&1
if ERRORLEVEL 1 (
    call :log ERROR "Node.js not found"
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
    call :log WARN "Port 3000 is already in use"
    for /f "tokens=5" %%p in ('netstat -ano ^| findstr ":3000 " ^| findstr "LISTENING"') do (
        call :log WARN "  PID %%p on port 3000"
    )
    choice /C YN /M "Continue anyway"
    if ERRORLEVEL 2 (
        call :log INFO "User aborted"
        exit /b 1
    )
)

cd /d "%FRONTEND%"

REM ---- Install dependencies ------------------------------------------------
if not exist "node_modules" (
    call :log INFO "Installing frontend dependencies..."
    call :run "npm install" npm install
    if ERRORLEVEL 1 (
        call :log ERROR "npm install failed"
        pause
        exit /b 1
    )
    call :log OK "Dependencies installed"
) else (
    call :log OK "node_modules exists"
)

REM ---- Fix corrupted source maps -------------------------------------------
for %%f in ("node_modules\lucide-react\dist\esm\icons\*.map") do (
    powershell -Command "$b=[System.IO.File]::ReadAllBytes('%%f'); if($b[0]-eq 0){Remove-Item '%%f' -Force; Write-Host '  Removed corrupted: %%~nxf'}" 2>nul
)

REM ---- Start frontend (detached via wmic) ----------------------------------
call :log INFO "Starting Vite on port 3000..."

> "%LOGDIR%\launch-frontend.bat" (
    echo @echo off
    echo cd /d "%FRONTEND%"
    echo node "node_modules\vite\bin\vite.js" --port 3000 --host 0.0.0.0 ^> "%LOGDIR%\frontend.log" 2^>^&1
)

wmic process call create 'cmd.exe /c "%LOGDIR%\launch-frontend.bat"' >nul 2>&1
call :log OK "Frontend process launched (detached)"

REM ---- Wait for frontend to be ready ---------------------------------------
call :log INFO "Waiting for frontend to respond..."
set /a RETRIES=0
:wait_loop
timeout /t 2 /nobreak >nul 2>&1
set /a RETRIES+=1
curl -s http://localhost:3000 >nul 2>&1
if ERRORLEVEL 1 (
    if %RETRIES% GEQ 15 (
        call :log ERROR "Frontend did not respond within 30 seconds"
        echo          Check %LOGDIR%\frontend.log
        pause
        exit /b 1
    )
    goto wait_loop
)

call :log STEP "Frontend is running"

echo.
echo ================================================
echo   Frontend Running
echo ================================================
echo.
echo   URL:  http://localhost:3000
echo   Log:  %LOGDIR%\frontend.log
echo.
echo   Close this window — frontend keeps running.
echo   Run scripts\stop.bat to stop it.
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
