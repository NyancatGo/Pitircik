param([string]$Port = 'COM5', [int]$DurumTekrar = 0, [int]$WriteTimeoutMs = 1500)
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$sp = New-Object System.IO.Ports.SerialPort $Port, 115200, 'None', 8, 'One'
$sp.NewLine = "`n"
$sp.ReadTimeout = 200
$sp.WriteTimeout = $WriteTimeoutMs
$sp.Handshake = [System.IO.Ports.Handshake]::None
$sp.DtrEnable = $false
$sp.RtsEnable = $false
$sp.Encoding = [System.Text.Encoding]::UTF8
$out = New-Object System.Text.StringBuilder
$logYol = Join-Path $PSScriptRoot '..\kayitlar\seri_test.log'

function Drain($ms) {
  $end = (Get-Date).AddMilliseconds($ms)
  while ((Get-Date) -lt $end) {
    try { $s = $sp.ReadExisting(); if ($s) { [void]$out.Append($s); Write-Host -NoNewline $s } } catch {}
    Start-Sleep -Milliseconds 50
  }
}
function Send($cmd, $wait) {
  Write-Host "`n>>> $cmd"
  [void]$out.Append("`n>>> $cmd`n")
  try { $sp.Write($cmd + "`n") }
  catch { Write-Host "YAZMA ZAMAN ASIMI: $($_.Exception.Message)" -ForegroundColor Red; [void]$out.Append("YAZMA ZAMAN ASIMI`n") }
  Drain $wait
}

$cikis = 0
try {
  $sp.Open()
  if ($DurumTekrar -gt 0) {
    # N ardisik /durum: her yazim zaman asimina dusmeden cevap almali
    Start-Sleep -Milliseconds 150
    try { [void]$sp.ReadExisting() } catch {}
    $ok = 0; $sureler = @()
    for ($i = 1; $i -le $DurumTekrar; $i++) {
      $tamam = $false
      $sw = [System.Diagnostics.Stopwatch]::StartNew()
      try {
        $sp.Write("/durum`n")
        $tampon = ''
        while ($sw.ElapsedMilliseconds -lt 1500) {
          try { $tampon += $sp.ReadExisting() } catch {}
          if ($tampon -match '\[Durum\]' -and $tampon -match 'Yigin min bos') { $tamam = $true; break }
          Start-Sleep -Milliseconds 20
        }
      } catch {
        Write-Host ("  [{0}] YAZMA ZAMAN ASIMI: {1}" -f $i, $_.Exception.Message) -ForegroundColor Red
      }
      $sw.Stop()
      if ($tamam) { $ok++; $sureler += $sw.ElapsedMilliseconds } else { Write-Host ("  [{0}] FAIL ({1} ms)" -f $i, $sw.ElapsedMilliseconds) -ForegroundColor Red }
      Start-Sleep -Milliseconds 100
    }
    $ort = if ($sureler.Count) { [int](($sureler | Measure-Object -Average).Average) } else { 0 }
    $en = if ($sureler.Count) { ($sureler | Measure-Object -Maximum).Maximum } else { 0 }
    Write-Host ("SONUC: {0}/{1} PASS (ortalama {2} ms, en uzun {3} ms)" -f $ok, $DurumTekrar, $ort, $en)
    if ($ok -ne $DurumTekrar) { $cikis = 1 }
  } else {
    Write-Host "--- BOOT (kart acilirken 16 sn dinleniyor) ---"
    Drain 16000
    Send '/durum' 1500
    Send '/yardim' 1000
    Send '/bulanik 8 0 5' 1000
    Send '/bulanik 0 1.8 10' 1000
    Send '/sicaklik 31' 800
    Send '/sicaklik' 800
    Send '/sicaklik sensor' 800
    foreach ($y in 'happy','sad','surprised','dizzy','idle') { Send "/yuz $y" 800 }
    Send '/ses 40' 800
    Send '/cevrimdisi' 800
    Send '/durum' 1500
    Send '/sor PWM nedir?' 9000
    Send '/sor Merhaba Pitircik' 9000
    Send '/durum' 1500
    Send '/cevrimici' 800
    Send '/uyku 8' 800
    Drain 10000
    Send '/yuz idle' 800
    Send '/uyku 60' 800
    Send '/ses 85' 800          # sunum sesi; test sirasinda 40'a kisilmisti
    Send '/durum' 1500
    [System.IO.File]::WriteAllText($logYol, $out.ToString())
  }
} catch {
  Write-Host "`nHATA ($Port): $($_.Exception.Message)" -ForegroundColor Red
  Write-Host 'COM portuna erisilemedi ya da yazma zaman asimina ugradi; robot USB kablosunu cikarip 2 sn sonra takin.' -ForegroundColor Yellow
  $cikis = 1
} finally {
  if ($sp.IsOpen) { try { $sp.Close() } catch {} }
  $sp.Dispose()
}
exit $cikis
