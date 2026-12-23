@echo off
chcp 65001 >nul
title Pitircik Ses Ornekleri
powershell -NoProfile -Command ^
  "foreach ($s in @('nova','shimmer','sage')) { " ^
  "  Write-Host ('>>> Caliniyor: ' + $s.ToUpper()) -ForegroundColor Cyan; " ^
  "  $yol = '%~dp0..\kayitlar\ses_ornek_' + $s + '.wav'; " ^
  "  if (-not (Test-Path $yol)) { Write-Host '    dosya yok'; continue }; " ^
  "  $p = New-Object System.Media.SoundPlayer ($yol); " ^
  "  $p.PlaySync(); " ^
  "  Start-Sleep -Milliseconds 600 " ^
  "}"
echo.
echo Hangisini begendin? Sohbete yaz: nova / shimmer / sage
pause
