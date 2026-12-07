param([string]$Port = 'COM5')
$ErrorActionPreference = 'Stop'
$sp = New-Object System.IO.Ports.SerialPort $Port, 115200, 'None', 8, 'One'
$sp.NewLine = "`n"
$sp.ReadTimeout = 200
$sp.DtrEnable = $false
$sp.RtsEnable = $false
$out = New-Object System.Text.StringBuilder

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
  $sp.Write($cmd + "`n")
  Drain $wait
}

try {
  $sp.Open()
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
  Send '/durum' 1500
} finally {
  if ($sp.IsOpen) { $sp.Close() }
  $sp.Dispose()
}
[System.IO.File]::WriteAllText('C:\Users\baran\Pitircik\kayitlar\seri_test.log', $out.ToString())
