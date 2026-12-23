@echo off
chcp 65001 >nul
title Pitircik Wi-Fi
rem Robotun hangi Wi-Fi'a girecegini secme penceresi. Bu siyah pencere hemen kapanir, asil pencere acilir.
set "PY=%~dp0..\.venv\Scripts\pythonw.exe"
if not exist "%PY%" (
  echo HATA: .venv bulunamadi: %PY%
  echo Ayni isi yaziyla yapan arac: araclar\wifi_ayarla.bat
  pause
  exit /b 1
)
start "" "%PY%" "%~dp0wifi_arayuzu.py"
