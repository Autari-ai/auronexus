#requires -version 5.1
$ErrorActionPreference = "Stop"
$repoRoot = Split-Path -Parent $PSScriptRoot

Push-Location "$repoRoot\backend"
Write-Host "Starting Auronexus on http://127.0.0.1:8765 ..."
Start-Process "http://127.0.0.1:8765"
uv run uvicorn app.main:app --port 8765 --host 127.0.0.1
Pop-Location
