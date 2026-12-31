# @@AD@@ sitesini kurar veya günceller.
# Yönetici PowerShell: powershell -ExecutionPolicy Bypass -File .\kur.ps1
# Var olan ayar dosyasına ve verilere dokunmaz.
#Requires -RunAsAdministrator
$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot

$Ad = '@@AD@@'
$Tek = '@@TEK@@'
$Kok = "C:\Siteler\$Ad"
$Uyg = "$Kok\uygulama"
$Veri = "$Kok\veri"
$EnvDosya = "$Kok\ayarlar.env"
$Gorev = "Site-$Ad"

function Calistir($Program, [string[]]$Argumanlar) {
    & $Program @Argumanlar
    if ($LASTEXITCODE -ne 0) { throw "$Program $LASTEXITCODE koduyla bitti" }
}

New-Item -ItemType Directory -Force $Veri | Out-Null
if (-not (Test-Path $EnvDosya)) {
    $b = New-Object byte[] 48
    [Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($b)
    $gizli = [Convert]::ToBase64String($b) -replace '[+/=]', ''
    $satirlar = "GIZLI_ANAHTAR=$gizli", "IZINLI_ADRESLER=@@ALAN@@,localhost,127.0.0.1", 'HTTPS_ZORUNLU=1', "VERI_KLASORU=$Veri",
        'HOST=127.0.0.1', 'PORT=@@PORT@@', 'ASPNETCORE_URLS=http://127.0.0.1:@@PORT@@', 'NODE_ENV=production'
    [IO.File]::WriteAllLines($EnvDosya, [string[]]$satirlar)
    Write-Host "Ayar dosyası oluşturuldu: $EnvDosya"
}
# Site, yetkisi düşük "Yerel Hizmet" (S-1-5-19) hesabıyla çalışır; ayarı yalnızca o ve yöneticiler okur.
Calistir icacls @($EnvDosya, '/inheritance:r', '/grant:r', '*S-1-5-32-544:F', '*S-1-5-18:F', '*S-1-5-19:R', '/q')
Calistir icacls @($Veri, '/inheritance:r', '/grant:r', '*S-1-5-32-544:(OI)(CI)F', '*S-1-5-18:(OI)(CI)F', '*S-1-5-19:(OI)(CI)M', '/q')

if (Get-ScheduledTask $Gorev -ErrorAction SilentlyContinue) {
    Stop-ScheduledTask $Gorev
    Start-Sleep 2
}
Get-NetTCPConnection -State Listen -LocalPort @@PORT@@ -ErrorAction SilentlyContinue | ForEach-Object {
    $s = Get-CimInstance Win32_Process -Filter "ProcessId=$($_.OwningProcess)"
    if ($s.ExecutablePath -like "$Kok\*" -or $s.CommandLine -like "*$Uyg*") { Stop-Process -Id $s.ProcessId -Force; Start-Sleep 1 }
    else { throw "@@PORT@@ portunu başka bir program kullanıyor: $($s.Name)" }
}

# Eski sürüm 'eski' klasöründe kalır; sorun çıkarsa geri dönülebilir.
if (Test-Path $Uyg) {
    if (Test-Path "$Kok\eski") { Remove-Item "$Kok\eski" -Recurse -Force }
    Move-Item $Uyg "$Kok\eski"
}
Copy-Item uygulama $Uyg -Recurse

switch ($Tek) {
    { $_ -in 'fastapi', 'flask', 'django' } {
        $py = (Get-Command python -ErrorAction SilentlyContinue).Source
        if (-not $py -or $py -like '*WindowsApps*') { throw 'Python gerekli. Bütün kullanıcılar için kurun: https://www.python.org/downloads' }
        Calistir $py @('-m', 'venv', "$Uyg\.venv")
        $Program = "$Uyg\.venv\Scripts\python.exe"
        Calistir $Program @('-m', 'pip', 'install', '--quiet', '--disable-pip-version-check', '-r', "$Uyg\requirements.txt", '-c', "$Uyg\requirements.lock.txt")
        $Arg = '@@ARG@@'
    }
    'express' {
        $Program = (Get-Command node -ErrorAction SilentlyContinue).Source
        if (-not $Program) { throw 'Node.js 22 veya üstü gerekli: https://nodejs.org' }
        Push-Location $Uyg; try { Calistir npm.cmd @('ci', '--omit=dev', '--no-audit', '--no-fund') } finally { Pop-Location }
        $Arg = 'sunucu.js'
    }
    { $_ -in 'razor', 'blazor' } { $Program = "$Uyg\@@DLL@@.exe"; $Arg = '' }
}

# Ayarları okuyup siteyi başlatan betik; site kapanırsa yeniden açar.
$baslat = @"
Set-Location '$Uyg'
Get-Content '$EnvDosya' | ForEach-Object { `$ad, `$deger = `$_ -split '=', 2; if (`$deger) { [Environment]::SetEnvironmentVariable(`$ad, `$deger) } }
while (`$true) {
    cmd /c "`"$Program`" $Arg > `"$Veri\site.log`" 2>&1"
    Start-Sleep 3
}
"@
[IO.File]::WriteAllText("$Kok\baslat.ps1", $baslat, (New-Object Text.UTF8Encoding $true))

if ($Tek -eq 'django') {
    Get-Content $EnvDosya | ForEach-Object { $ad, $deger = $_ -split '=', 2; if ($deger) { [Environment]::SetEnvironmentVariable($ad, $deger) } }
    Push-Location $Uyg
    try {
        Calistir $Program @('manage.py', 'migrate', '--no-input')
        Calistir $Program @('manage.py', 'collectstatic', '--no-input')
    } finally { Pop-Location }
}

$eylem = New-ScheduledTaskAction -Execute 'powershell.exe' -Argument "-NoProfile -ExecutionPolicy Bypass -File `"$Kok\baslat.ps1`""
$ne = New-ScheduledTaskTrigger -AtStartup
$kim = New-ScheduledTaskPrincipal -UserId 'S-1-5-19' -LogonType ServiceAccount
$ayar = New-ScheduledTaskSettingsSet -ExecutionTimeLimit ([TimeSpan]::Zero) -RestartCount 99 -RestartInterval (New-TimeSpan -Minutes 1) -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries
Register-ScheduledTask $Gorev -Action $eylem -Trigger $ne -Principal $kim -Settings $ayar -Force | Out-Null
Start-ScheduledTask $Gorev

for ($i = 0; $i -lt 30; $i++) {
    Start-Sleep 1
    try {
        Invoke-WebRequest 'http://127.0.0.1:@@PORT@@/saglik' -UseBasicParsing | Out-Null
        Write-Host 'Çalışıyor: http://127.0.0.1:@@PORT@@ (yalnızca bu sunucudan). Dışarı açmak için YAYINLAMA.md içindeki Caddy adımı.'
        exit 0
    } catch { }
}
Write-Host "Site yanıt vermedi. Günlük: $Veri\site.log"
exit 1
