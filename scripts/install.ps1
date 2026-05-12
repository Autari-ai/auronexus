#requires -version 5.1
$ErrorActionPreference = "Stop"
$repoRoot = Split-Path -Parent $PSScriptRoot

Write-Host "Checking uv..."
if (-not (Get-Command uv -ErrorAction SilentlyContinue)) {
    Invoke-WebRequest -Uri https://astral.sh/uv/install.ps1 -UseBasicParsing | Invoke-Expression
}

Write-Host "Checking pnpm..."
if (-not (Get-Command pnpm -ErrorAction SilentlyContinue)) {
    Invoke-WebRequest -Uri https://get.pnpm.io/install.ps1 -UseBasicParsing | Invoke-Expression
}

Write-Host "Installing backend deps..."
Push-Location "$repoRoot\backend"
uv sync
Pop-Location

Write-Host "Installing frontend deps..."
Push-Location "$repoRoot\frontend"
pnpm install
pnpm build
Pop-Location

Write-Host "Done. Run .\scripts\run.ps1 to start Auronexus."
