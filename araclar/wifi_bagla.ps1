param([string]$Port = 'COM5')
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

# 2) Mobil Etkin Nokta kapaliysa normal Wi-Fi arayuzunu sec
if (-not $hotspotMode) {
  $ipObj = $allIps |
    Sort-Object @{ Expression = { if ($_.InterfaceAlias -like '*Wi-Fi*') { 0 } else { 1 } } } |
    Select-Object -First 1
  if ($ipObj) { $wifiIp = $ipObj.IPAddress }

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
else { Write-Host 'UYARI: Mobil Etkin Nokta kapali. Kopru okul/yurt Wi-Fi agindaki robotu kabul etmez; once etkin noktayi ac.' -ForegroundColor Yellow }
if ($detectedSsid) { Write-Host "Algilanan Wi-Fi : $detectedSsid" }
if ($wifiIp)       { Write-Host "Laptop Kopru IP : $wifiIp" }
Write-Host ''

if ($detectedSsid) {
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
$guvenli = Read-Host 'Wi-Fi sifresi (yildizla gizlenir, kaydedilmez)' -AsSecureString
$bstr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($guvenli)
try { $pass = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($bstr) }
finally { [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($bstr) }
$guvenli = $null

if (-not $wifiIp) {
  $wifiIp = (Read-Host 'Laptop IP adresi bulunamadi, elle girin').Trim()
}

Write-Host ''
Write-Host "ESP32 ($Port) uzerinden baglaniyor, lutfen bekle (10-20 sn)..." -ForegroundColor Yellow

$sp = New-Object System.IO.Ports.SerialPort $Port, 115200, 'None', 8, 'One'
$sp.NewLine = "`n"
$sp.ReadTimeout = 200
$sp.WriteTimeout = 1500
$sp.Handshake = [System.IO.Ports.Handshake]::None
$sp.DtrEnable = $false
$sp.RtsEnable = $false
$sp.Encoding = [System.Text.Encoding]::UTF8

$log = ''
try {
  $sp.Open()
  Start-Sleep -Milliseconds 300
  $null = $sp.ReadExisting()

  # Temiz sira: once ssid/kopru/cevrimici, en son /sifre (tek WiFi.begin + otomatik /ping)
  $sp.Write("/ssid $ssid`n");   Start-Sleep -Milliseconds 220
  $sp.Write("/kopru $wifiIp`n"); Start-Sleep -Milliseconds 220
  $sp.Write("/cevrimici`n");     Start-Sleep -Milliseconds 220
  $sp.Write("/sifre $pass`n")
  $pass = $null

  $deadline = (Get-Date).AddSeconds(20)
  $pingSeenAt = $null
  $wifiSeenAt = $null
  $baglanSent = $false

  while ((Get-Date) -lt $deadline) {
    try {
      $chunk = $sp.ReadExisting()
      if ($chunk) {
        $log += $chunk
        Write-Host -NoNewline $chunk
        if (-not $wifiSeenAt -and $log -match '\[Ag\] Wi-Fi baglandi') {
          $wifiSeenAt = Get-Date
        }
        if (-not $pingSeenAt -and ($log -match '\[Kopru\] /ping' -or $log -match 'kopru=ok')) {
          $pingSeenAt = (Get-Date).AddMilliseconds(1500)
        }
      }
    } catch {}
    if ($wifiSeenAt -and -not $baglanSent -and -not $pingSeenAt -and ((Get-Date) - $wifiSeenAt).TotalSeconds -ge 4) {
      $sp.Write("/baglan`n")
      $baglanSent = $true
    }
    if ($pingSeenAt -and (Get-Date) -ge $pingSeenAt) { break }
    Start-Sleep -Milliseconds 80
  }

  $sp.Write("/durum`n")
  $dEnd = (Get-Date).AddMilliseconds(1500)
  while ((Get-Date) -lt $dEnd) {
    try {
      $chunk = $sp.ReadExisting()
      if ($chunk) { $log += $chunk; Write-Host -NoNewline $chunk }
    } catch {}
    Start-Sleep -Milliseconds 60
  }
} catch {
  $pass = $null
  Write-Host "`nHATA ($Port): $($_.Exception.Message)" -ForegroundColor Red
  Write-Host 'COM portuna yazma zaman asimina ugramis olabilir; robot USB kablosunu cikarip 2 sn sonra takin.' -ForegroundColor Yellow
  exit 1
} finally {
  $pass = $null
  if ($sp.IsOpen) { $sp.Close() }
  $sp.Dispose()
}

Write-Host ''
if ($log -match 'kopru=ok|Kopru=OK' -and $log -match 'openai=var') {
  Write-Host '==================================================' -ForegroundColor Green
  Write-Host "  TAMAM! PITIRCIK AI'YA BAGLANDI!" -ForegroundColor Green
  Write-Host "  Buton 1'e basili tutup konusabilirsin." -ForegroundColor Green
  Write-Host '==================================================' -ForegroundColor Green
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
