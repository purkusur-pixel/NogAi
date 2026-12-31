# @@AD@@ sitesinin dosyalarını yerleştirir.
# Yönetici PowerShell: powershell -ExecutionPolicy Bypass -File .\kur.ps1
#Requires -RunAsAdministrator
$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
$Kok = 'C:\Siteler\@@AD@@'
New-Item -ItemType Directory -Force $Kok | Out-Null
if (Test-Path "$Kok\uygulama") {
    if (Test-Path "$Kok\eski") { Remove-Item "$Kok\eski" -Recurse -Force }
    Move-Item "$Kok\uygulama" "$Kok\eski"
}
Copy-Item uygulama "$Kok\uygulama" -Recurse
Write-Host "Dosyalar $Kok\uygulama içinde. Dışarı açmak için YAYINLAMA.md içindeki Caddy adımı."
