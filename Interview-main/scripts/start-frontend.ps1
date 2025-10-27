# start-frontend.ps1
# Usage: run from repository root: .\scripts\start-frontend.ps1
# Installs frontend dependencies if needed and starts the dev server. Sets REACT_APP_BACKEND_URL for the session if not already set.

$ErrorActionPreference = 'Stop'

$frontend = Join-Path $PSScriptRoot '..\frontend'
Set-Location $frontend

if (-not $env:REACT_APP_BACKEND_URL) {
    $env:REACT_APP_BACKEND_URL = 'http://localhost:8000'
}

Write-Host "Using REACT_APP_BACKEND_URL = $env:REACT_APP_BACKEND_URL"

# Prefer yarn if available
if ((Test-Path 'yarn.lock') -and (Get-Command yarn -ErrorAction SilentlyContinue)) {
    Write-Host "Installing dependencies with yarn..."
    yarn install
    Write-Host "Starting frontend with yarn start..."
    yarn start
} else {
    Write-Host "Yarn not detected or yarn.lock missing; falling back to npm. Using --legacy-peer-deps to avoid peer conflicts."
    npm install --legacy-peer-deps
    npm start
}
