# setup-backend.ps1
# Usage: run from repository root: .\scripts\setup-backend.ps1
# Creates a Python virtual environment in backend/.venv and installs requirements

$ErrorActionPreference = 'Stop'

$backend = Join-Path $PSScriptRoot '..\backend'
Set-Location $backend

Write-Host "Using backend folder: $backend"

Write-Host "Creating virtual environment (\.venv)..."
python -m venv .venv

$venvPython = Join-Path $backend '.venv\Scripts\python.exe'
if (-Not (Test-Path $venvPython)) {
    Write-Error "Python venv not created or python not found. Ensure 'python' points to Python 3.10/3.11."
    exit 1
}

Write-Host "Upgrading pip and installing requirements (this may take a while)..."
& $venvPython -m pip install --upgrade pip
& $venvPython -m pip install -r requirements.txt

Write-Host "\nBackend setup complete. Start the server with: .\scripts\start-backend.ps1"
