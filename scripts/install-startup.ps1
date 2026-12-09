# Registers the remote to start hidden at login. Run once on the target PC (no admin needed).
# Firewall rule needs admin: run this script elevated once, or accept the Windows prompt on first run.
param([int]$Port = 8080)
$root = Split-Path $PSScriptRoot -Parent
$node = (Get-Command node).Source
$startup = [Environment]::GetFolderPath('Startup')
$vbs = Join-Path $startup 'samsung-remote.vbs'
@"
Set sh = CreateObject("WScript.Shell")
sh.CurrentDirectory = "$root"
sh.Run """$node"" src\main.js", 0, False
"@ | Set-Content -Path $vbs -Encoding ASCII
Write-Host "Startup entry: $vbs"
$isAdmin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole('Administrator')
if ($isAdmin) {
  New-NetFirewallRule -DisplayName 'Samsung Remote' -Direction Inbound -Protocol TCP -LocalPort $Port -Profile Private -Action Allow -ErrorAction SilentlyContinue | Out-Null
  Write-Host "Firewall: TCP $Port allowed (Private profile)"
} else {
  Write-Host "Not admin: skipped firewall rule. Allow node.exe on Private networks when Windows asks."
}
