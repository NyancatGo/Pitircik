@echo off
chcp 65001 >nul
title Pitircik Otomatik Wi-Fi Baglayici
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0wifi_bagla.ps1"
echo.
pause
