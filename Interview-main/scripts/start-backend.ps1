# start-backend.ps1
# Usage: run from repository root: .\scripts\start-backend.ps1
# Starts the backend using the venv python (no activation required)

$ErrorActionPreference = 'Stop'

$backend = Join-Path $PSScriptRoot '..\backend'
Set-Location $backend

$venvPython = Join-Path $backend '.venv\Scripts\python.exe'
if (-Not (Test-Path $venvPython)) {
    Write-Error "Virtualenv not found in $backend\.venv. Run .\scripts\setup-backend.ps1 first."
    exit 1
}

Write-Host "Starting backend (uvicorn) on http://localhost:8000 ..."
& $venvPython -m uvicorn server:app --reload --host 0.0.0.0 --port 8000
