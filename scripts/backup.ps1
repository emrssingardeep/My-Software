# Backup English Lab data
param([string]$OutDir = "$PSScriptRoot\..\backups")

$root = Split-Path $PSScriptRoot -Parent
Set-Location $root

$timestamp = Get-Date -Format "yyyy-MM-dd_HH-mm-ss"
$backupPath = "$OutDir\backup_$timestamp"
New-Item -ItemType Directory -Force -Path $backupPath | Out-Null

Write-Host "Backing up PostgreSQL..." -ForegroundColor Yellow
$env_content = Get-Content "$root\.env" | ConvertFrom-StringData -ErrorAction SilentlyContinue
docker compose exec -T postgres pg_dump -U elabuser englishlab > "$backupPath\postgres.sql"

Write-Host "Backing up MinIO data..." -ForegroundColor Yellow
docker run --rm --volumes-from (docker compose ps -q minio) -v "${backupPath}:/backup" alpine tar czf /backup/minio.tar.gz /data

Write-Host ""
Write-Host "Backup saved to: $backupPath" -ForegroundColor Green
