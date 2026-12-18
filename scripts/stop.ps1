# Stop English Lab
$root = Split-Path $PSScriptRoot -Parent
Set-Location $root
docker compose down
Write-Host "English Lab stopped." -ForegroundColor Yellow
