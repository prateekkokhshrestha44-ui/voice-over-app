@echo off
cd /d "%~dp0"
set "PYTHONUTF8=1"
if not exist .venv\Scripts\python.exe (
  echo Voice Over is not set up yet. Please run setup.bat first.
  pause
  exit /b 1
)
.venv\Scripts\python.exe server.py %*
if errorlevel 1 pause
