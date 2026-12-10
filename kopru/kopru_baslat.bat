@echo off
chcp 65001 >nul
title Pitircik Kopru
set "PY=%~dp0..\.venv\Scripts\python.exe"
if not exist "%PY%" (
  echo HATA: .venv bulunamadi: %PY%
  pause
  exit /b 1
)
rem Pencere anahtar eklenmeden once acilmis bir programdan baslatildiysa anahtari kullanici ayarlarindan al
rem (deger hicbir yere yazdirilmaz)
if not defined OPENAI_API_KEY (
  for /f "tokens=2,*" %%A in ('reg query "HKCU\Environment" /v OPENAI_API_KEY 2^>nul ^| findstr /i "OPENAI_API_KEY"') do set "OPENAI_API_KEY=%%B"
)
if not defined PITIRCIK_ROBOT_ANAHTARI (
  for /f "tokens=2,*" %%A in ('reg query "HKCU\Environment" /v PITIRCIK_ROBOT_ANAHTARI 2^>nul ^| findstr /i "PITIRCIK_ROBOT_ANAHTARI"') do set "PITIRCIK_ROBOT_ANAHTARI=%%B"
)
if defined OPENAI_API_KEY (
  echo OPENAI_API_KEY: VAR
) else (
  echo OPENAI_API_KEY: YOK  ^(Windows ortam degiskenine eklenmeli; kopru OpenAI'siz calisir^)
)
echo.
"%PY%" "%~dp0pitircik_kopru.py"
echo.
echo Kopru durdu.
pause
