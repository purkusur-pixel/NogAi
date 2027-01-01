@echo off
chcp 65001 >nul
title NogAi Studio - GitHub yukleme
set "NOGAI_BAT=%~f0"
powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -Command "$t=[IO.File]::ReadAllText($env:NOGAI_BAT,[Text.Encoding]::UTF8);& ([scriptblock]::Create($t.Substring($t.LastIndexOf('#BETIK'+'#')+7)))"
echo.
echo Pencereyi kapatmak icin bir tusa basin.
pause >nul
exit /b
#BETIK#
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
[Console]::OutputEncoding = New-Object System.Text.UTF8Encoding $false
[Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12
[Net.ServicePointManager]::Expect100Continue = $false
Add-Type -AssemblyName System.IO.Compression
Add-Type -AssemblyName System.IO.Compression.FileSystem

$Depo = 'purkusur-pixel/NogAi'; $Surum = '1.20.2'; $Etiket = "v$Surum"
$ZipOzet = '5d6a1e53133a12f6839d193da9fe0fe3be93b70ed24a871f2a54be19799b99d4'
$Kurulum = [ordered]@{
  'NogAiStudio-Fark-1.20.2.zip' = '4a2881a0cbe35a14b75467648e7227b7063bfadb61f321861d66fafb27cc7d1b'
  'NogAiStudio-Guncelleme-1.19.0-1.20.2.exe' = '3d6a223d6cf191311bd68822775f66dc641d920016909e2d5616562d7fba433a'
}
$GhAdres = 'https://github.com/cli/cli/releases/download/v2.98.0/gh_2.98.0_windows_amd64.zip'
$GhOzet = 'c28c7b3b584967a05b74d9eaf7481bff24ddc34930bf2d6e442c148236561eb1'
$Api = 'https://api.github.com'; $Yukle = 'https://uploads.github.com'
$Calisma = Join-Path $env:LOCALAPPDATA 'NogAiYukleme'
$script:Anahtar = ''

function Baslik($t) { Write-Host ''; Write-Host $t -ForegroundColor Cyan }
function Tamam($t) { Write-Host "  [tamam] $t" -ForegroundColor Green }
function Bilgi($t) { Write-Host "  $t" }
function Dur($t) { throw "DUR:$t" }
function Ozet($yol) { (Get-FileHash -LiteralPath $yol -Algorithm SHA256).Hash.ToLowerInvariant() }

# GitHub'a istek. Başarısız yanıtta .Kod alanı durum kodudur, hata atmaz.
function Istek($yontem, $yol, $govde) {
  for ($d = 1; ; $d++) {
    $kod = 0; $metin = ''
    try {
      $r = [Net.HttpWebRequest]::Create($(if ($yol -like 'http*') { $yol } else { $Api + $yol }))
      $r.Method = $yontem; $r.UserAgent = 'NogAi-Yukle'; $r.Accept = 'application/vnd.github+json'; $r.Timeout = 180000
      $r.Headers.Add('Authorization', "Bearer $($script:Anahtar)"); $r.Headers.Add('X-GitHub-Api-Version', '2022-11-28')
      if ($null -ne $govde) {
        $b = [Text.Encoding]::UTF8.GetBytes((ConvertTo-Json -InputObject $govde -Depth 8 -Compress))
        $r.ContentType = 'application/json; charset=utf-8'; $r.ContentLength = $b.Length
        $a = $r.GetRequestStream(); $a.Write($b, 0, $b.Length); $a.Close()
      }
      $y = $r.GetResponse()
    } catch {
      $w = $_.Exception; while ($w -and -not ($w -is [Net.WebException])) { $w = $w.InnerException }
      $y = if ($w) { $w.Response } else { $null }
      if (-not $y) { $metin = "$($_.Exception.Message)" }
    }
    if ($y) {
      $kod = [int]$y.StatusCode
      $o = New-Object IO.StreamReader($y.GetResponseStream(), [Text.Encoding]::UTF8); $metin = $o.ReadToEnd(); $o.Close(); $y.Close()
    }
    $gecici = $kod -eq 0 -or $kod -ge 500 -or $kod -eq 429 -or ($kod -eq 403 -and $metin -match 'rate limit')
    if ($gecici -and $d -lt 5) { Bilgi "Bağlantı sorunu, yeniden deneniyor ($d/4)..."; Start-Sleep -Seconds (5 * $d); continue }
    $veri = $null; if ($metin) { try { $veri = ConvertFrom-Json $metin } catch { } }
    return [pscustomobject]@{ Kod = $kod; Veri = $veri; Metin = $metin }
  }
}
function Gerek($s, $is) {
  if ($s.Kod -ge 200 -and $s.Kod -lt 300) { return $s.Veri }
  $ek = if ($s.Veri -and $s.Veri.message) { $s.Veri.message } else { $s.Metin }
  if ($s.Kod -eq 0) { Dur "$is yapılamadı: internet bağlantısı kurulamadı. ($ek)" }
  Dur "$is yapılamadı. GitHub'ın yanıtı ($($s.Kod)): $ek"
}

function DosyaGonder($adres, $yol) {
  $boy = (Get-Item -LiteralPath $yol).Length; $ad = [IO.Path]::GetFileName($yol)
  $r = [Net.HttpWebRequest]::Create($adres)
  $r.Method = 'POST'; $r.UserAgent = 'NogAi-Yukle'; $r.Accept = 'application/vnd.github+json'; $r.ContentType = 'application/octet-stream'
  $r.Headers.Add('Authorization', "Bearer $($script:Anahtar)")
  $r.ContentLength = $boy; $r.AllowWriteStreamBuffering = $false; $r.Timeout = 1200000; $r.ReadWriteTimeout = 600000
  $f = [IO.File]::Open($yol, 'Open', 'Read', 'Read')
  try {
    $a = $r.GetRequestStream(); $t = New-Object byte[] 1048576; $giden = [long]0; $son = -1; $bas = Get-Date
    while (($n = $f.Read($t, 0, $t.Length)) -gt 0) {
      $a.Write($t, 0, $n); $giden += $n; $yuzde = [int][Math]::Floor(100 * $giden / $boy)
      if ($yuzde -ne $son) {
        $son = $yuzde; $sn = ((Get-Date) - $bas).TotalSeconds
        $kalan = if ($sn -gt 5) { ', kalan yaklaşık ' + [Math]::Ceiling($sn / $giden * ($boy - $giden) / 60) + ' dk' } else { '' }
        Write-Host ("`r  {0}: %{1}  ({2:N0} / {3:N0} MB{4})          " -f $ad, $yuzde, ($giden / 1MB), ($boy / 1MB), $kalan) -NoNewline
      }
    }
    $a.Close(); Write-Host "`r  ${ad}: gönderildi, GitHub'ın yanıtı bekleniyor...                              " -NoNewline
    $y = $r.GetResponse(); $o = New-Object IO.StreamReader($y.GetResponseStream(), [Text.Encoding]::UTF8); $m = $o.ReadToEnd(); $o.Close(); $y.Close()
    Write-Host ''; return ConvertFrom-Json $m
  } finally { $f.Close(); try { $r.Abort() } catch { } }
}

function DosyaBul($ad, $ozet, $klasorler) {
  foreach ($k in $klasorler) {
    $kalip = [IO.Path]::GetFileNameWithoutExtension($ad) + '*' + [IO.Path]::GetExtension($ad)
    foreach ($f in @(Get-ChildItem -LiteralPath $k -Filter $kalip -File -ErrorAction SilentlyContinue)) { if ((Ozet $f.FullName) -eq $ozet) { return $f.FullName } }
  }
  return $null
}

function GitHubGirisi {
  foreach ($d in 'GH_TOKEN', 'GITHUB_TOKEN', 'GH_HOST') { [Environment]::SetEnvironmentVariable($d, $null, 'Process') }
  $env:GH_CONFIG_DIR = Join-Path $Calisma 'gh-ayar'; $env:GH_PROMPT_DISABLED = '1'
  $gh = Join-Path $Calisma 'gh\bin\gh.exe'
  if (-not (Test-Path -LiteralPath $gh)) {
    Bilgi "GitHub'ın resmi giriş aracı indiriliyor (yaklaşık 15 MB)..."
    $z = Join-Path $Calisma 'gh.zip'
    try { (New-Object Net.WebClient).DownloadFile($GhAdres, $z) } catch { Dur "GitHub aracı indirilemedi. İnternet bağlantınızı denetleyip yeniden çalıştırın. ($($_.Exception.Message))" }
    if ((Ozet $z) -ne $GhOzet) { Remove-Item -LiteralPath $z; Dur 'İndirilen GitHub aracı doğrulanamadı. Yeniden çalıştırın.' }
    $null = New-Item -ItemType Directory -Force -Path (Split-Path -Parent $gh); $a = [IO.Compression.ZipFile]::OpenRead($z)
    try { [IO.Compression.ZipFileExtensions]::ExtractToFile($a.GetEntry('bin/gh.exe'), $gh, $true) } finally { $a.Dispose() }
    Remove-Item -LiteralPath $z
  }
  $script:Gh = $gh
  $ErrorActionPreference = 'Continue'
  $script:Anahtar = "$(& $gh auth token --hostname github.com 2>$null)".Trim()
  if ($script:Anahtar) { $s = Istek 'GET' '/user' $null; if ($s.Kod -eq 401) { $script:Anahtar = '' } }
  if (-not $script:Anahtar) {
    Write-Host ''
    Write-Host '  Şimdi tarayıcıda GitHub açılacak:' -ForegroundColor Yellow
    Write-Host '   1. purkusur-pixel hesabıyla giriş yapın.' -ForegroundColor Yellow
    Write-Host '   2. Aşağıda "one-time code" yanında yazan 8 karakterli kodu sayfaya yazın (kopyalandıysa Ctrl+V).' -ForegroundColor Yellow
    Write-Host '   3. "Authorize github" düğmesine basın, sonra bu pencereye dönün.' -ForegroundColor Yellow
    Write-Host '  Şifrenizi yalnızca github.com sayfasına yazın, bu pencereye yazmayın.' -ForegroundColor Yellow
    Write-Host ''
    Start-Process 'https://github.com/login/device'
    '' | & $gh auth login --hostname github.com --git-protocol https --web --clipboard --skip-ssh-key --scopes workflow
    if ($LASTEXITCODE -ne 0) { Dur 'GitHub girişi tamamlanmadı. Yeniden çalıştırıp kodu 15 dakika içinde girin.' }
    $script:Anahtar = "$(& $gh auth token --hostname github.com 2>$null)".Trim()
    if (-not $script:Anahtar) { Dur 'GitHub girişi tamamlanmadı. Yeniden çalıştırın.' }
  }
}

function Cikis {
  if ($script:Gh -and -not (Get-Command gh -ErrorAction SilentlyContinue)) {
    $ErrorActionPreference = 'Continue'; & $script:Gh auth logout --hostname github.com 2>$null | Out-Null
  }
}

function DepoDosyalari($zip) {
  $z = [IO.Compression.ZipFile]::OpenRead($zip); $yerel = [ordered]@{}; $onceki = @{}; $sha = [Security.Cryptography.SHA1]::Create()
  try {
    foreach ($e in $z.Entries) {
      if (-not $e.Name) { continue }
      $s = $e.Open(); $m = New-Object IO.MemoryStream; $s.CopyTo($m); $s.Close(); $v = $m.ToArray()
      if ($e.FullName -eq 'onceki.json') { $onceki = @{}; foreach ($x in (ConvertFrom-Json ([Text.Encoding]::UTF8.GetString($v))).PSObject.Properties) { $onceki[$x.Name] = @($x.Value) } }
      if ($e.FullName -eq 'surum-notu.md') { $script:Notlar = [Text.Encoding]::UTF8.GetString($v) }
      if (-not $e.FullName.StartsWith('NogAi/')) { continue }
      $h = [Text.Encoding]::ASCII.GetBytes("blob $($v.Length)`0"); $t = New-Object byte[] ($h.Length + $v.Length)
      [Array]::Copy($h, $t, $h.Length); [Array]::Copy($v, 0, $t, $h.Length, $v.Length)
      $yerel[$e.FullName.Substring(6)] = [pscustomobject]@{ Veri = $v; Sha = -join ($sha.ComputeHash($t) | ForEach-Object { $_.ToString('x2') }) }
    }
  } finally { $z.Dispose() }
  if (-not $script:Notlar -or -not $yerel.Contains('README.md')) { Dur 'NogAi-depo.zip beklenen içerikte değil.' }

  $ref = Istek 'GET' "/repos/$Depo/git/ref/heads/main" $null
  if ($ref.Kod -eq 404 -or $ref.Kod -eq 409) {
    $d = Istek 'GET' "/repos/$Depo/branches" $null
    if ($d.Kod -eq 200 -and @($d.Veri | Where-Object { $_ }).Count) { Dur "Depoda 'main' dalı yok ama başka bir dal var. Üzerine yazmamak için durdum." }
    Bilgi 'Depo boş, ilk dosya gönderiliyor...'
    $null = Gerek (Istek 'PUT' "/repos/$Depo/contents/LICENSE" @{ message = 'Lisans'; branch = 'main'; author = $script:Kim; committer = $script:Kim; content = [Convert]::ToBase64String($yerel['LICENSE'].Veri) }) 'İlk dosyayı gönderme'
    $ref = Istek 'GET' "/repos/$Depo/git/ref/heads/main" $null
  }
  $ust = (Gerek $ref 'Depoyu okuma').object.sha
  $agac = (Gerek (Istek 'GET' "/repos/$Depo/git/commits/$ust" $null) 'Depoyu okuma').tree.sha
  $l = Gerek (Istek 'GET' "/repos/$Depo/git/trees/${agac}?recursive=1" $null) 'Depoyu okuma'
  if ($l.truncated) { Dur 'Depoda beklenenden çok dosya var. Üzerine yazmamak için durdum.' }
  $uzak = @{}; foreach ($x in @($l.tree)) { if ($x -and $x.type -ne 'tree') { $uzak[$x.path] = $x.sha } }
  # kaynak.zip depoda kendiliğinden açılıp silinir; açık olan bu sürümse yeniden gönderilmez.
  $kz = New-Object IO.Compression.ZipArchive (New-Object IO.MemoryStream (,$yerel['kaynak.zip'].Veri))
  try { $s = $kz.GetEntry('kaynak/extension/package.json').Open(); $m = New-Object IO.MemoryStream; $s.CopyTo($m); $s.Close(); $v = $m.ToArray() } finally { $kz.Dispose() }
  $h = [Text.Encoding]::ASCII.GetBytes("blob $($v.Length)`0"); $kSha = -join ($sha.ComputeHash([byte[]]($h + $v)) | ForEach-Object { $_.ToString('x2') })
  $kaynakAcik = $uzak['kaynak/extension/package.json'] -eq $kSha
  $deponun = { param($p) $p -like 'kaynak/*' -or $p -eq 'katalog.json' }   # deponun kendi işleri yazar
  $sorun = @(foreach ($p in $uzak.Keys) {
    if ((& $deponun $p) -or ($p -eq 'uygulama.json')) { continue }
    if ($yerel.Contains($p) -and $yerel[$p].Sha -eq $uzak[$p]) { continue }
    if ($onceki.ContainsKey($p) -and $onceki[$p] -contains $uzak[$p]) { continue }   # önceki sürümden, değişmemiş
    if ($p -like 'paketler/*' -and -not $yerel.Contains($p)) { continue }   # başkasının onayladığınız skill'i, dokunulmaz
    $p
  })
  if ($sorun.Count) { Dur ("Depoda bu paketten olmayan veya sonradan değişmiş dosyalar var, üzerine yazmamak için durdum:`n    " + (($sorun | Sort-Object | Select-Object -First 10) -join "`n    ")) }
  $eksik = @($yerel.Keys | Where-Object { $(if ($uzak.ContainsKey($_)) { $yerel[$_].Sha -ne $uzak[$_] -and -not (& $deponun $_) } else { -not ($_ -eq 'kaynak.zip' -and $kaynakAcik) }) })
  $silinecek = @($uzak.Keys | Where-Object { -not (& $deponun $_) -and -not $yerel.Contains($_) -and $onceki.ContainsKey($_) -and $onceki[$_] -contains $uzak[$_] })
  if (-not $eksik.Count -and -not $silinecek.Count) { Tamam 'Depo dosyaları zaten yüklü.'; return }
  $girdi = @(); $i = 0
  foreach ($p in $eksik) {
    $i++; Write-Host ("`r  Dosya $i / $($eksik.Count) gönderiliyor...      ") -NoNewline
    $b = Gerek (Istek 'POST' "/repos/$Depo/git/blobs" @{ encoding = 'base64'; content = [Convert]::ToBase64String($yerel[$p].Veri) }) "$p dosyasını gönderme"
    if ($b.sha -ne $yerel[$p].Sha) { Dur "$p dosyası bozuk ulaştı. Yeniden çalıştırın." }
    $girdi += @{ path = $p; mode = '100644'; type = 'blob'; sha = $b.sha }
  }
  Write-Host ''
  foreach ($p in $silinecek) { $girdi += @{ path = $p; mode = '100644'; type = 'blob'; sha = $null } }
  $t = Gerek (Istek 'POST' "/repos/$Depo/git/trees" @{ base_tree = $agac; tree = $girdi }) 'Dosyaları depoya ekleme'
  $c = Gerek (Istek 'POST' "/repos/$Depo/git/commits" @{ message = "NogAi Studio $Surum"; tree = $t.sha; parents = @($ust); author = $script:Kim; committer = $script:Kim }) 'Dosyaları depoya ekleme'
  $null = Gerek (Istek 'PATCH' "/repos/$Depo/git/refs/heads/main" @{ sha = $c.sha; force = $false }) 'Dosyaları depoya ekleme'
  Tamam "$($eksik.Count) dosya depoya eklendi veya güncellendi."
}

function SurumBul {
  $l = @(Gerek (Istek 'GET' "/repos/$Depo/releases?per_page=100" $null) 'Sürümleri okuma' | ForEach-Object { $_ } | Where-Object { $_ -and $_.tag_name -eq $Etiket })
  $y = @($l | Where-Object { -not $_.draft }); if ($y.Count) { return $y[0] }
  if ($l.Count) { return $l[0] }
  return $null
}

function SurumYayimla($dosyalar) {
  $s = SurumBul
  if (-not $s) {
    $s = Gerek (Istek 'POST' "/repos/$Depo/releases" @{ tag_name = $Etiket; target_commitish = 'main'; name = "NogAi Studio $Surum"; body = $script:Notlar; draft = $true }) 'Sürüm taslağını açma'
    Tamam "$Etiket taslağı açıldı. Dosyalar tamamlanana kadar kimse görmez."
  }
  foreach ($ad in $dosyalar.Keys) {
    $yol = $dosyalar[$ad]; $boy = (Get-Item -LiteralPath $yol).Length
    for ($d = 1; ; $d++) {
      $var = @(Gerek (Istek 'GET' "/repos/$Depo/releases/$($s.id)/assets?per_page=100" $null) 'Yüklenen dosyaları okuma' | ForEach-Object { $_ } | Where-Object { $_ -and $_.name -eq $ad })
      if ($var.Count) {
        $v = $var[0]
        if ($v.state -eq 'uploaded' -and $v.size -eq $boy -and (-not $v.digest -or $v.digest -eq "sha256:$($Kurulum[$ad])")) { Tamam "$ad yüklü."; break }
        if ($v.state -eq 'uploaded' -and -not $s.draft) { Dur "Yayındaki sürümde aynı adlı ama farklı bir $ad var. Üzerine yazmamak için durdum." }
        $null = Gerek (Istek 'DELETE' "/repos/$Depo/releases/assets/$($v.id)" $null) "Yarım kalan $ad dosyasını temizleme"
      }
      if ($d -gt 4) { Dur "$ad yüklenemedi. Bağlantınız düzelince bu dosyayı yeniden çalıştırın, yüklenenler korunur." }
      try { $null = DosyaGonder "$Yukle/repos/$Depo/releases/$($s.id)/assets?name=$ad" $yol }
      catch { Write-Host ''; Bilgi "Yükleme kesildi ($($_.Exception.Message)). Yeniden deneniyor ($d/4)..."; Start-Sleep -Seconds (5 * $d) }
    }
  }
  if ($s.draft) {
    $null = Gerek (Istek 'PATCH' "/repos/$Depo/releases/$($s.id)" @{ draft = $false; make_latest = 'true' }) 'Sürümü yayımlama'
    Tamam "NogAi Studio $Surum yayımlandı."
  } else { Tamam "NogAi Studio $Surum zaten yayında." }
}

function Ana {
  Write-Host "NogAi Studio $Surum GitHub'a yükleniyor" -ForegroundColor White
  Bilgi "Depo: https://github.com/$Depo"
  $null = New-Item -ItemType Directory -Force -Path $Calisma

  Baslik '1/5  Dosyalar denetleniyor (bir iki dakika sürebilir)'
  $ind = $null; try { $ind = (Get-ItemProperty 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Explorer\Shell Folders').'{374DE290-123F-4565-9164-39C4925E467B}' } catch { }
  $k = @(@((Split-Path -Parent $env:NOGAI_BAT), $ind, (Join-Path $HOME 'Downloads')) | Where-Object { $_ -and (Test-Path -LiteralPath $_) } | Select-Object -Unique)
  $zip = DosyaBul 'NogAi-depo.zip' $ZipOzet $k
  if (-not $zip) { Dur "Güncel NogAi-depo.zip bulunamadı. Dosyayı bu .bat ile aynı klasöre koyun." }
  $dosyalar = [ordered]@{}; $yok = @()
  foreach ($ad in $Kurulum.Keys) { $y = DosyaBul $ad $Kurulum[$ad] $k; if ($y) { $dosyalar[$ad] = $y } else { $yok += $ad } }
  if ($yok.Count) { Dur ("Şu kurulum dosyaları İndirilenler klasöründe yok veya bozuk:`n    " + ($yok -join "`n    ")) }
  Tamam 'Bütün dosyalar yerinde ve sağlam.'

  Baslik '2/5  GitHub girişi'
  GitHubGirisi
  $u = Gerek (Istek 'GET' '/user' $null) 'Hesabı okuma'
  # Hesabın e-posta adresi ve adı herkese açık geçmişe yazılmasın diye GitHub'ın gizli adresi kullanılır.
  $script:Kim = @{ name = "$($u.login)"; email = "$($u.id)+$($u.login)@users.noreply.github.com" }
  $r = Istek 'GET' "/repos/$Depo" $null
  if ($r.Kod -eq 404 -or ($r.Kod -eq 200 -and -not $r.Veri.permissions.push)) {
    Cikis; Dur "'$($u.login)' hesabının $Depo deposuna yazma izni yok. Tarayıcıda GitHub'dan çıkıp purkusur-pixel hesabıyla girin, sonra yeniden çalıştırın."
  }
  $null = Gerek $r 'Depoyu okuma'; Tamam "$($u.login) hesabıyla girildi."

  Baslik '3/5  Depo dosyaları'
  DepoDosyalari $zip

  Baslik '4/5  Sürüm 1.20.0 artımlı güncelleme paketi (NogAiStudio-Fark-1.20.0.zip)'
  SurumYayimla $dosyalar

  Baslik '5/5  Kısa açıklama ve etiketler'
  $a = Istek 'PATCH' "/repos/$Depo" @{ description = 'Türkçe yazarak iş yaptırdığınız masaüstü yapay zekâ programı: belge, sunu, veri analizi, video, web sitesi. Windows, Mac ve Linux. Evren API anahtarıyla çalışır.' }
  $b = Istek 'PUT' "/repos/$Depo/topics" @{ names = @('yapay-zeka', 'turkce', 'ai-agent', 'desktop-app', 'evren-api', 'windows', 'macos', 'linux') }
  if ($a.Kod -eq 200 -and $b.Kod -eq 200) { Tamam 'Eklendi.' } else { Bilgi 'Eklenemedi. Önemli değil, depo sayfasından elle yazabilirsiniz.' }
  Bilgi 'Tam kurulum dosyaları (Win/Mac/Linux) GitHub Actions tarafından sürüm yayımlandığı anda otomatik olarak tek seferde derlenir.'
  Cikis

  Write-Host ''; Write-Host 'BİTTİ. Her şey GitHub''a yüklendi.' -ForegroundColor Green
  Bilgi "https://github.com/$Depo"
  try { Start-Process "https://github.com/$Depo" } catch { }
}

try { Ana; exit 0 } catch {
  $m = "$($_.Exception.Message)"
  Write-Host ''; Write-Host ''
  if ($m.StartsWith('DUR:')) { Write-Host ('  ' + $m.Substring(4)) -ForegroundColor Red }
  else { Write-Host "  Beklenmeyen hata: $m" -ForegroundColor Red; Write-Host "  Satır: $($_.InvocationInfo.ScriptLineNumber)" -ForegroundColor DarkGray }
  Write-Host ''; Write-Host '  Sorun giderilince bu dosyaya yeniden çift tıklayın, kaldığı yerden sürer.' -ForegroundColor Yellow
  exit 1
}
