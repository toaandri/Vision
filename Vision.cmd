@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\pythonw.exe" (
  echo Installez d'abord Vision avec scripts\setup.ps1.
  pause
  exit /b 1
)
start "" "%~dp0.venv\Scripts\pythonw.exe" -m vision.app
