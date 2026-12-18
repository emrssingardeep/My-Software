# Start English Lab
$ErrorActionPreference = "Stop"
$root = Split-Path $PSScriptRoot -Parent

if (-not (Test-Path "$root\.env")) {
    Write-Host "Creating .env from .env.example..." -ForegroundColor Yellow
    Copy-Item "$root\.env.example" "$root\.env"
    Write-Host "IMPORTANT: Edit .env and set strong passwords before first run!" -ForegroundColor Red
    exit 1
}

Set-Location $root

$mode = $env:AI_MODE
if ($mode -eq "offline" -or $mode -eq "hybrid") {
    Write-Host "Starting with Ollama (offline AI)..." -ForegroundColor Cyan
    docker compose -f docker-compose.yml -f docker-compose.ollama.yml up -d --build
} else {
    docker compose up -d --build
}

Write-Host ""
Write-Host "English Lab is starting..." -ForegroundColor Green
Write-Host "Waiting for services..." -ForegroundColor Yellow
Start-Sleep -Seconds 15

$ip = (Get-NetIPAddress -AddressFamily IPv4 | Where-Object { $_.InterfaceAlias -notlike "*Loopback*" -and $_.InterfaceAlias -notlike "*Bluetooth*" } | Select-Object -First 1).IPAddress
Write-Host ""
Write-Host "Open in browser:" -ForegroundColor Green
Write-Host "  Local:   http://localhost" -ForegroundColor Cyan
Write-Host "  LAN:     http://$ip" -ForegroundColor Cyan
Write-Host ""
Write-Host "Default logins: admin/Admin@123  teacher1/Teacher@123  student1/Student@123"
