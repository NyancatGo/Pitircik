param([string]$Port = 'COM5', [switch]$YalnizAdres)
# Robotu laptopun agina baglar: laptopun Mobil Etkin Noktasi ya da laptopun da bagli oldugu telefon hotspot'u.
# -YalnizAdres: Wi-Fi ayni, yalniz laptopun adresi degisti. Soru sormaz.
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

$wifiIp = $null
$detectedSsid = ''
$hotspotMode = $false

# 1) Oncelik: Windows Mobil Etkin Nokta aciksa onu sec (parola OKUNMAZ)
$allIps = Get-NetIPAddress -AddressFamily IPv4 -ErrorAction SilentlyContinue |
  Where-Object { $_.IPAddress -ne '127.0.0.1' -and $_.IPAddress -notlike '169.254.*' }
$hotspotIpObj = $allIps | Where-Object { $_.IPAddress -eq '192.168.137.1' } | Select-Object -First 1

try {
  $profile = [Windows.Networking.Connectivity.NetworkInformation, Windows.Networking.Connectivity, ContentType=WindowsRuntime]::GetInternetConnectionProfile()
  if ($profile) {
    $mgr = [Windows.Networking.NetworkOperators.NetworkOperatorTetheringManager, Windows.Networking.NetworkOperators, ContentType=WindowsRuntime]::CreateFromConnectionProfile($profile)
    if ($mgr.TetheringOperationalState -eq 'On' -and $hotspotIpObj) {
      $cfg = $mgr.GetCurrentAccessPointConfiguration()
      $detectedSsid = $cfg.Ssid
      $wifiIp = '192.168.137.1'
      $hotspotMode = $true
    }
  }
} catch {}

# 2) Mobil Etkin Nokta kapaliysa normal Wi-Fi arayuzunu sec. Yalniz gercek kartlar: robota Tailscale ya da
#    VPN adresi yazilirsa kopruyu bir daha bulamaz.
if (-not $hotspotMode) {
  $kartlar = @(Get-NetAdapter -Physical -ErrorAction SilentlyContinue | Where-Object { $_.Status -eq 'Up' } |
    ForEach-Object { $_.ifIndex })
  $ipObj = $allIps | Where-Object { $kartlar -contains $_.InterfaceIndex } |
    Sort-Object @{ Expression = { if ($_.InterfaceAlias -like '*Wi-Fi*') { 0 } else { 1 } } } |
    Select-Object -First 1
  if (-not $ipObj) {
    Write-Host 'HATA: Laptop Wi-Fi''a bagli degil. Robotta hicbir sey degismedi.' -ForegroundColor Red
    Write-Host 'Telefonunun hotspot''unu ac, laptopu ona bagla, sonra bu dosyayi yeniden calistir.' -ForegroundColor Yellow
    exit 1
  }
  $wifiIp = $ipObj.IPAddress

  try {
    $wlan = netsh wlan show interfaces 2>$null
    foreach ($line in $wlan) {
      if ($line -match '^\s*SSID\s*:\s*(.+)$') {
        $detectedSsid = $Matches[1].Trim()
        break
      }
    }
  } catch {}
}

Write-Host '==================================================' -ForegroundColor Cyan
Write-Host '  PITIRCIK OTOMATIK WI-FI BAGLAYICI' -ForegroundColor Cyan
Write-Host '==================================================' -ForegroundColor Cyan
if ($hotspotMode)  { Write-Host 'Mod             : Windows Mobil Etkin Nokta (direkt laptop baglantisi)' -ForegroundColor Green }
else {
  Write-Host 'Mod             : laptopun bagli oldugu Wi-Fi (telefonunun hotspot''u olmali)' -ForegroundColor Green
  Write-Host 'Okul ya da yurt agini secme: orada cihazlar birbirini gormez.' -ForegroundColor Yellow
}
if ($detectedSsid) { Write-Host "Algilanan Wi-Fi : $detectedSsid" }
Write-Host "Laptop Kopru IP : $wifiIp"
Write-Host ''

if ($YalnizAdres) {
  $ssid = $detectedSsid
} elseif ($detectedSsid) {
  $ssidInput = Read-Host "Wi-Fi adi [Enter = $detectedSsid]"
  $ssid = if ([string]::IsNullOrWhiteSpace($ssidInput)) { $detectedSsid } else { $ssidInput.Trim() }
} else {
  $ssid = (Read-Host 'Wi-Fi adi').Trim()
}

if ([string]::IsNullOrWhiteSpace($ssid)) {
  Write-Host 'HATA: Wi-Fi adi bos olamaz.' -ForegroundColor Red
  exit 1
}

# Sifre yazilirken yildizla gizlenir; duz metne yalnizca karta gonderilecegi an cevrilir.
$pass = ''
if (-not $YalnizAdres) {
  Write-Host 'Robot bu aga daha once baglandiysa sifreyi bos birakip Enter''a bas: yalniz laptopun adresi guncellenir.'
  $guvenli = Read-Host 'Wi-Fi sifresi (yildizla gizlenir, kaydedilmez)' -AsSecureString
  $bstr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($guvenli)
  try { $pass = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($bstr) }
  finally { [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($bstr) }
  $guvenli = $null
}

# Kopru yalniz tanidigi aglari kabul eder: robotun bu agini ona bildir.
# Seri port acildiktan sonra cagrilir; acilamazsa calisan robotun kaydi bozulmasin.
$agDosyasi = Join-Path $PSScriptRoot '..\kayitlar\robot_agi.txt'
function AgiBildir {
  if ($hotspotMode) {
    Remove-Item $agDosyasi -ErrorAction SilentlyContinue
  } else {
    $null = New-Item -ItemType Directory -Force (Split-Path $agDosyasi)
    [System.IO.File]::WriteAllText($agDosyasi, "$wifiIp/$($ipObj.PrefixLength)")
  }
}

Write-Host ''
Write-Host "ESP32 ($Port) uzerinden baglaniyor, lutfen bekle (20-40 sn)..." -ForegroundColor Yellow

$sp = New-Object System.IO.Ports.SerialPort $Port, 115200, 'None', 8, 'One'
$sp.NewLine = "`n"
$sp.ReadTimeout = 200
$sp.WriteTimeout = 1500
$sp.Handshake = [System.IO.Ports.Handshake]::None
$sp.DtrEnable = $true
$sp.RtsEnable = $true
$sp.Encoding = [System.Text.Encoding]::UTF8

$log = ''
$isaret = 0          # son komuttan sonra gelen yazinin basi

function Oku([double]$sn, [string]$kalip) {
  $son = (Get-Date).AddSeconds($sn)
  while ((Get-Date) -lt $son) {
    try {
      $chunk = $sp.ReadExisting()
      if ($chunk) { $script:log += $chunk; Write-Host -NoNewline $chunk }
    } catch {}
    if ($kalip -and $script:log.Substring($script:isaret) -match $kalip) { return $true }
    Start-Sleep -Milliseconds 60
  }
  return $false
}
function Gonder([string]$komut, [string]$cevap) {
  foreach ($deneme in 1..3) {
    $script:isaret = $script:log.Length
    $sp.Write("$komut`n")
    if (Oku 2.5 $cevap) { return }
  }
  throw "robot cevap vermedi (beklenen: $cevap)"
}

try {
  $sp.Open()
  AgiBildir
  # Port acilinca kart yeniden baslar; acilis bitmeden yazilan komut kaybolur.
  if (Oku 3 'ESP-ROM|aciliyor') { $null = Oku 35 'Pitircik hazir' }
  $null = Oku 0.4 ''

  Gonder "/kopru $wifiIp" 'Kopru adresi'
  $sp.Write("/cevrimici`n")
  $null = Oku 0.4 ''
  if ($pass) {
    Gonder "/ssid $ssid" 'SSID kaydedildi'
    Gonder "/sifre $pass" 'Sifre kaydedildi'
    $pass = $null
    $null = Oku 40 'Wi-Fi baglandi[\s\S]*/ping -> HTTP -?\d+.*\n'
  } else {
    Gonder '/baglan' 'Baglaniliyor'
    $null = Oku 25 '/ping -> HTTP -?\d+.*\n'
  }
  $log = $log.Substring($isaret)
  $isaret = 0
  $sp.Write("/durum`n")
  $null = Oku 1.5 'Yigin min bos.*\n'
} catch {
  $pass = $null
  Write-Host "`nHATA ($Port): $($_.Exception.Message)" -ForegroundColor Red
  Write-Host 'Seri monitor aciksa kapat. Olmazsa robotun USB kablosunu cikarip 2 sn sonra tak.' -ForegroundColor Yellow
  exit 1
} finally {
  $pass = $null
  if ($sp.IsOpen) { $sp.Close() }
  $sp.Dispose()
}

Write-Host ''
if ($log -match '/ping -> HTTP 200' -and $log -match 'openai=var') {
  Write-Host '==================================================' -ForegroundColor Green
  Write-Host "  TAMAM! PITIRCIK AI'YA BAGLANDI!" -ForegroundColor Green
  Write-Host "  Buton 1'e basili tutup konusabilirsin." -ForegroundColor Green
  Write-Host '==================================================' -ForegroundColor Green
} elseif ($log -match 'HTTP 403') {
  Write-Host '==================================================' -ForegroundColor Yellow
  Write-Host '  Kopru bu agi kabul etmedi.' -ForegroundColor Yellow
  Write-Host '  Kopru penceresini kapat, kopru_baslat.bat ile yeniden ac, tekrar dene.' -ForegroundColor Yellow
  Write-Host '==================================================' -ForegroundColor Yellow
} elseif ($log -match 'Wi-Fi baglandi' -or $log -match 'WiFi=OK') {
  Write-Host '==================================================' -ForegroundColor Yellow
  Write-Host '  Wi-Fi baglandi ama kopruye ulasilamadi (kopru=yok).' -ForegroundColor Yellow
  Write-Host "  1) Kopru acik mi bak. 2) Guvenlik duvarini kontrol et (http://${wifiIp}:5000/ping)." -ForegroundColor Yellow
  Write-Host '==================================================' -ForegroundColor Yellow
} else {
  Write-Host '==================================================' -ForegroundColor Red
  Write-Host '  Wi-Fi baglanamadi.' -ForegroundColor Red
  Write-Host '  Hotspot 2,4 GHz mi ve sifre dogru mu kontrol edip tekrar dene.' -ForegroundColor Red
  Write-Host '==================================================' -ForegroundColor Red
}
