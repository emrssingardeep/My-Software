# Open firewall for English Lab LAN access (run as Administrator)
#Requires -RunAsAdministrator

$port = 80
$ruleName = "English Lab HTTP"

$existing = Get-NetFirewallRule -DisplayName $ruleName -ErrorAction SilentlyContinue
if ($existing) {
    Write-Host "Firewall rule already exists." -ForegroundColor Yellow
} else {
    New-NetFirewallRule -DisplayName $ruleName -Direction Inbound -Protocol TCP -LocalPort $port -Action Allow
    Write-Host "Firewall rule added: allow TCP port $port inbound." -ForegroundColor Green
}

$ip = (Get-NetIPAddress -AddressFamily IPv4 | Where-Object { $_.InterfaceAlias -notlike "*Loopback*" -and $_.InterfaceAlias -notlike "*Bluetooth*" } | Select-Object -First 1).IPAddress
Write-Host ""
Write-Host "Students can access at: http://$ip" -ForegroundColor Cyan
