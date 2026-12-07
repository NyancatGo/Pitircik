@echo off
chcp 65001 >nul
title Pitircik Kopru
set "PY=%~dp0..\.venv\Scripts\python.exe"
if not exist "%PY%" (
  echo HATA: .venv bulunamadi: %PY%
  pause
  exit /b 1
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
