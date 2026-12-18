# Show English Lab status
$root = Split-Path $PSScriptRoot -Parent
Set-Location $root

$ip = (Get-NetIPAddress -AddressFamily IPv4 | Where-Object { $_.InterfaceAlias -notlike "*Loopback*" -and $_.InterfaceAlias -notlike "*Bluetooth*" } | Select-Object -First 1).IPAddress

Write-Host "=== English Lab Status ===" -ForegroundColor Cyan
docker compose ps
Write-Host ""
Write-Host "LAN URL: http://$ip" -ForegroundColor Green

try {
    $resp = Invoke-WebRequest -Uri "http://localhost/api/health" -UseBasicParsing -TimeoutSec 5
    Write-Host "API health: OK" -ForegroundColor Green
} catch {
    Write-Host "API health: UNREACHABLE" -ForegroundColor Red
}
