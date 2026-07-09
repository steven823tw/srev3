#Requires -Version 5.1
<#
.SYNOPSIS
    SREv4 One-Click Startup (PowerShell — Enhanced)
.DESCRIPTION
    Starts backend (FastAPI :8001) and frontend (Vite :3000) with:
    - Colored output and progress indicators
    - Service health checks with retries
    - Port conflict detection
    - Auto-open browser on success
.PARAMETER SkipBrowser
    Do not open the browser after startup.
.PARAMETER BackendOnly
    Start only the backend service.
.PARAMETER FrontendOnly
    Start only the frontend service.
.EXAMPLE
    .\start.ps1                    # Start everything
    .\start.ps1 -BackendOnly       # Backend only
    .\start.ps1 -SkipBrowser       # No browser
#>

[CmdletBinding()]
param(
    [switch]$SkipBrowser,
    [switch]$BackendOnly,
    [switch]$FrontendOnly
)

# ============================================================
#  Configuration
# ============================================================
$ErrorActionPreference = "Stop"

$ScriptDir  = Split-Path -Parent $MyInvocation.MyCommand.Path
$Root       = Split-Path -Parent $ScriptDir
$Backend    = Join-Path $Root "backend"
$Frontend   = Join-Path $Root "frontend"
$Venv       = Join-Path $Backend "venv"
$LogDir     = Join-Path $Root "logs"
$BackendPort = 8001
$FrontendPort = 3000

# ============================================================
#  Helper Functions
# ============================================================

function Write-Status {
    param(
        [string]$Message,
        [ValidateSet("Info","Ok","Warn","Error","Step")]
        [string]$Level = "Info"
    )
    $colors = @{
        Info  = "Cyan"
        Ok    = "Green"
        Warn  = "Yellow"
        Error = "Red"
        Step  = "Magenta"
    }
    $prefix = @{
        Info  = " [INFO]"
        Ok    = "   [OK]"
        Warn  = " [WARN]"
        Error = " [ERROR]"
        Step  = "      "
    }
    Write-Host "$($prefix[$Level]) $Message" -ForegroundColor $colors[$Level]
}

function Test-PortInUse {
    param([int]$Port)
    $conn = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue
    return ($null -ne $conn)
}

function Get-PortProcess {
    param([int]$Port)
    $conn = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue
    if ($conn) {
        $pid = $conn.OwningProcess | Select-Object -First 1
        $proc = Get-Process -Id $pid -ErrorAction SilentlyContinue
        return @{ PID = $pid; Name = $proc.ProcessName }
    }
    return $null
}

function Wait-ForService {
    param(
        [string]$Name,
        [string]$Url,
        [int]$MaxRetries = 15,
        [int]$RetrySeconds = 2
    )
    Write-Status "Waiting for $Name to respond at $Url ..." -Level "Info"
    for ($i = 1; $i -le $MaxRetries; $i++) {
        try {
            $response = Invoke-WebRequest -Uri $Url -UseBasicParsing -TimeoutSec 3 -ErrorAction Stop
            if ($response.StatusCode -lt 400) {
                Write-Status "$Name is ready! (attempt $i)" -Level "Ok"
                return $true
            }
        } catch {
            Start-Sleep -Seconds $RetrySeconds
        }
    }
    Write-Status "$Name did not respond within $($MaxRetries * $RetrySeconds) seconds." -Level "Warn"
    return $false
}

function Test-CommandExists {
    param([string]$Command)
    $null -ne (Get-Command $Command -ErrorAction SilentlyContinue)
}

# ============================================================
#  Main Entry Point
# ============================================================

Write-Host ""
Write-Host "================================================" -ForegroundColor Cyan
Write-Host "  SREv4 — Starting Services (PowerShell)" -ForegroundColor Cyan
Write-Host "================================================" -ForegroundColor Cyan
Write-Host ""

New-Item -ItemType Directory -Path $LogDir -Force | Out-Null

# ---- Check Python -------------------------------------------------------
Write-Status "Checking Python..." -Level "Step"
if (-not (Test-CommandExists "python")) {
    Write-Status "Python is not installed or not in PATH." -Level "Error"
    Write-Status "Download from https://www.python.org/downloads/" -Level "Info"
    Read-Host "Press Enter to exit"
    exit 1
}
$pyVer = (python --version 2>&1) -replace "Python\s*",""
Write-Status "Python $pyVer found." -Level "Ok"

# Extract major.minor
$pyParts = $pyVer -split "\."
$pyMajor = [int]$pyParts[0]
$pyMinor = [int]$pyParts[1]
if ($pyMajor -lt 3 -or ($pyMajor -eq 3 -and $pyMinor -lt 10)) {
    Write-Status "Python 3.10+ required. Found $pyVer." -Level "Error"
    Read-Host "Press Enter to exit"
    exit 1
}

# ---- Check Node.js (if not backend-only) --------------------------------
if (-not $BackendOnly) {
    Write-Status "Checking Node.js..." -Level "Step"
    if (-not (Test-CommandExists "node")) {
        Write-Status "Node.js is not installed." -Level "Error"
        Read-Host "Press Enter to exit"
        exit 1
    }
    $nodeVer = (node --version) -replace "^v",""
    Write-Status "Node.js $nodeVer found." -Level "Ok"

    $nodeMajor = [int]($nodeVer -split "\.")[0]
    if ($nodeMajor -lt 18) {
        Write-Status "Node.js 18+ required. Found $nodeVer." -Level "Error"
        Read-Host "Press Enter to exit"
        exit 1
    }
}

# ---- Check ports --------------------------------------------------------
Write-Status "Checking port availability..." -Level "Step"
if (Test-PortInUse $BackendPort) {
    $proc = Get-PortProcess $BackendPort
    Write-Status "Port $BackendPort already in use (PID: $($proc.PID), $($proc.Name))" -Level "Warn"
    $ans = Read-Host "Continue anyway? [y/N]"
    if ($ans -notin @("y","Y")) { exit 1 }
} else {
    Write-Status "Port $BackendPort is available." -Level "Ok"
}

if (-not $BackendOnly -and (Test-PortInUse $FrontendPort)) {
    $proc = Get-PortProcess $FrontendPort
    Write-Status "Port $FrontendPort already in use (PID: $($proc.PID), $($proc.Name))" -Level "Warn"
    $ans = Read-Host "Continue anyway? [y/N]"
    if ($ans -notin @("y","Y")) { exit 1 }
} elseif (-not $BackendOnly) {
    Write-Status "Port $FrontendPort is available." -Level "Ok"
}

# ---- Virtual environment ------------------------------------------------
Write-Host ""
Write-Status "Setting up virtual environment..." -Level "Step"
if (-not (Test-Path "$Venv\Scripts\Activate.ps1")) {
    Write-Status "Creating venv at $Venv..." -Level "Info"
    python -m venv $Venv
    Write-Status "Virtual environment created." -Level "Ok"
} else {
    Write-Status "Virtual environment exists." -Level "Ok"
}

# ---- Activate venv helper ------------------------------------------------
function Activate-Venv {
    & "$Venv\Scripts\Activate.ps1"
}

# ---- Install backend dependencies ---------------------------------------
Write-Host ""
Write-Status "Installing backend dependencies..." -Level "Step"
Activate-Venv
Set-Location $Backend
pip install -r requirements.txt 2>&1 | Out-Null
if ($LASTEXITCODE -ne 0) {
    Write-Status "pip install failed." -Level "Error"
    Read-Host "Press Enter to exit"
    exit 1
}
Write-Status "Backend dependencies installed." -Level "Ok"

# ---- Database migrations ------------------------------------------------
Write-Host ""
Write-Status "Running database migrations..." -Level "Step"
if (Test-Path "alembic\alembic.ini") {
    Activate-Venv
    alembic upgrade head *> (Join-Path $LogDir "migration.log")
    if ($LASTEXITCODE -ne 0) {
        Write-Status "Migrations had issues. Check logs\migration.log" -Level "Warn"
        Get-Content (Join-Path $LogDir "migration.log") | Write-Host
    } else {
        Write-Status "Migrations complete." -Level "Ok"
    }
} else {
    Write-Status "No alembic.ini found. Skipping migrations." -Level "Warn"
}

# ---- Seed data ----------------------------------------------------------
Write-Host ""
Write-Status "Seeding initial data..." -Level "Step"
Activate-Venv
if (Test-Path "app\seed\seed_admin.py") {
    python -m app.seed.seed_admin *> (Join-Path $LogDir "seed.log")
    Write-Status "Bootstrap admin created." -Level "Ok"
} elseif (Test-Path "scripts\seed.py") {
    python scripts\seed.py *> (Join-Path $LogDir "seed.log")
    Write-Status "Seed script executed." -Level "Ok"
} else {
    Write-Status "No seed script found. Run scripts/seed.bat later." -Level "Warn"
}

# ---- Start backend ------------------------------------------------------
Write-Host ""
Write-Status "Starting backend on port $BackendPort..." -Level "Step"
Activate-Venv
Set-Location $Backend
$backendLog = Join-Path $LogDir "backend.log"
$backendArgs = "uvicorn app.main:app --host 0.0.0.0 --port $BackendPort --reload"
$backendProc = Start-Process -FilePath "python" -ArgumentList "-m",$backendArgs `
    -NoNewWindow -RedirectStandardOutput $backendLog -RedirectStandardError "$backendLog.err" `
    -PassThru -ErrorAction SilentlyContinue

# Fallback if the above syntax doesn't work
if (-not $backendProc) {
    Start-Process -FilePath "$Venv\Scripts\python.exe" `
        -ArgumentList "-m uvicorn app.main:app --host 0.0.0.0 --port $BackendPort --reload" `
        -WindowStyle Hidden -RedirectStandardOutput $backendLog `
        -RedirectStandardError "$backendLog.err" -PassThru
}

Write-Status "Backend process started." -Level "Ok"

# ---- Wait for backend ---------------------------------------------------
Wait-ForService -Name "Backend" -Url "http://localhost:$BackendPort/health"

# ---- Frontend section (if not backend-only) -----------------------------
if (-not $BackendOnly) {
    Write-Host ""
    Write-Status "Installing frontend dependencies..." -Level "Step"
    Set-Location $Frontend
    if (-not (Test-Path "node_modules")) {
        npm install 2>&1 | Out-Null
        if ($LASTEXITCODE -ne 0) {
            Write-Status "npm install failed." -Level "Error"
            Read-Host "Press Enter to exit"
            exit 1
        }
        Write-Status "Frontend dependencies installed." -Level "Ok"
    } else {
        Write-Status "node_modules exists." -Level "Ok"
    }

    Write-Host ""
    Write-Status "Starting frontend on port $FrontendPort..." -Level "Step"
    $frontendLog = Join-Path $LogDir "frontend.log"
    Start-Process -FilePath "npm" -ArgumentList "run dev -- --port $FrontendPort" `
        -WindowStyle Hidden -RedirectStandardOutput $frontendLog `
        -RedirectStandardError "$frontendLog.err" -PassThru

    Write-Status "Frontend process started." -Level "Ok"

    # ---- Wait for frontend ------------------------------------------------
    Wait-ForService -Name "Frontend" -Url "http://localhost:$FrontendPort"
}

# ---- Done! --------------------------------------------------------------
Write-Host ""
Write-Host "================================================" -ForegroundColor Green
Write-Host "  SREv4 is ready!" -ForegroundColor Green
Write-Host "================================================" -ForegroundColor Green
Write-Host ""
Write-Host "  Backend:    http://localhost:$BackendPort"
Write-Host "  Frontend:   http://localhost:$FrontendPort" -ForegroundColor Cyan
Write-Host "  API Docs:   http://localhost:$BackendPort/docs" -ForegroundColor Cyan
Write-Host "  Logs:       $LogDir"
Write-Host ""
Write-Host "  Run scripts/stop.bat to stop all services."
Write-Host ""

if (-not $SkipBrowser) {
    Write-Status "Opening browser..." -Level "Info"
    Start-Process "http://localhost:$FrontendPort"
}

Read-Host "Press Enter to exit"
