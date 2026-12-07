@echo off
chcp 65001 >nul
title Pitircik Ses Ornekleri
powershell -NoProfile -Command ^
  "foreach ($s in @('nova','shimmer','sage')) { " ^
  "  Write-Host ('>>> Caliniyor: ' + $s.ToUpper()) -ForegroundColor Cyan; " ^
  "  $p = New-Object System.Media.SoundPlayer ('C:\Users\baran\Pitircik\kayitlar\ses_ornek_' + $s + '.wav'); " ^
  "  $p.PlaySync(); " ^
  "  Start-Sleep -Milliseconds 600 " ^
  "}"
echo.
echo Hangisini begendin? Sohbete yaz: nova / shimmer / sage
pause
