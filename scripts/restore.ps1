# Restore English Lab from backup
param([Parameter(Mandatory)][string]$BackupDir)

$root = Split-Path $PSScriptRoot -Parent
Set-Location $root

if (-not (Test-Path $BackupDir)) {
    Write-Host "Backup directory not found: $BackupDir" -ForegroundColor Red
    exit 1
}

Write-Host "WARNING: This will overwrite current data!" -ForegroundColor Red
$confirm = Read-Host "Type YES to confirm"
if ($confirm -ne "YES") { exit 0 }

Write-Host "Restoring PostgreSQL..." -ForegroundColor Yellow
Get-Content "$BackupDir\postgres.sql" | docker compose exec -T postgres psql -U elabuser englishlab

if (Test-Path "$BackupDir\minio.tar.gz") {
    Write-Host "Restoring MinIO..." -ForegroundColor Yellow
    docker run --rm --volumes-from (docker compose ps -q minio) -v "${BackupDir}:/backup" alpine tar xzf /backup/minio.tar.gz -C /
}

Write-Host "Restore complete." -ForegroundColor Green
