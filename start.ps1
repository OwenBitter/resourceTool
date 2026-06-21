param(
    [string]$Mode = "dev"
)

$FlaskPort = 5000
$RootDir = Split-Path -Parent $MyInvocation.MyCommand.Path

function Kill-Port($port) {
    $lines = netstat -ano | findstr ":$port "
    foreach ($line in $lines) {
        $foundPid = ($line -split '\s+')[-1]
        if ($foundPid -and $foundPid -ne '0') {
            taskkill /f /pid $foundPid 2>$null | Out-Null
        }
    }
}

function Ensure-Venv {
    $venvPath = Join-Path $RootDir ".venv"
    if (-not (Test-Path $venvPath)) {
        Write-Host "[..] Creating Python virtual environment..."
        python -m venv $venvPath
        if ($LASTEXITCODE -ne 0) {
            Write-Host "[FAIL] Failed to create venv. Check Python installation."
            Read-Host "Press Enter to exit"
            exit 1
        }
        Write-Host "[..] Installing dependencies..."
        & (Join-Path $venvPath "Scripts" "python") -m pip install -r (Join-Path $RootDir "requirements.txt") -q
    }
}

function Build-Frontend {
    $frontendDir = Join-Path $RootDir "frontend"
    Push-Location $frontendDir
    if (-not (Test-Path "node_modules")) {
        Write-Host "[..] Installing frontend dependencies..."
        npm install
    }
    Write-Host "[..] Building frontend..."
    npm run build
    if ($LASTEXITCODE -eq 0) {
        Write-Host "[OK] Frontend built"
    } else {
        Write-Host "[FAIL] Frontend build failed"
    }
    Pop-Location
}

# ================================================================

# Kill leftover process
Kill-Port $FlaskPort

# Ensure venv
Ensure-Venv

if ($Mode -eq "dev" -or $Mode -eq "prod") {
    $modeLabel = "Dev"
    if ($Mode -eq "prod") { $modeLabel = "Production" }
    Write-Host "============================================"
    Write-Host "  resourceTool -- $modeLabel Mode"
    Write-Host "============================================"
    Write-Host ""

    Build-Frontend

    $venvPython = Join-Path $RootDir ".venv/Scripts/python"
    $appPath = Join-Path $RootDir "web/app.py"

    Write-Host "[OK] Starting server at http://localhost:$FlaskPort"
    Write-Host ""
    Write-Host "+-------------------------------------------+"
    Write-Host "|  http://localhost:$FlaskPort                  |"
    Write-Host "+-------------------------------------------+"
    Write-Host ""
    & $venvPython $appPath

} elseif ($Mode -eq "backend") {
    Write-Host "============================================"
    Write-Host "  resourceTool -- Backend API Only"
    Write-Host "============================================"
    Write-Host ""

    $venvPython = Join-Path $RootDir ".venv/Scripts/python"
    $appPath = Join-Path $RootDir "web/app.py"

    Write-Host "[OK] Starting backend at http://localhost:$FlaskPort"
    & $venvPython $appPath

} elseif ($Mode -eq "build") {
    Build-Frontend
    Write-Host "[OK] Build complete. Output in web/static/dist/"
    Write-Host "     Then run: .\start.ps1 backend"

} else {
    Write-Host "Usage: .\start.ps1 [dev|backend|build|prod]"
    Write-Host ""
    Write-Host "  dev      build frontend + start server (default)"
    Write-Host "  backend  start server only (skip frontend build)"
    Write-Host "  build    build frontend only"
    Write-Host "  prod     same as dev"
}
