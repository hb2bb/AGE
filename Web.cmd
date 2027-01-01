@echo off
setlocal
cd /d "%~dp0"
set "PY=%~dp0.tools\runtime\python.exe"
if not exist "%PY%" set "PY=python"
"%PY%" "%~dp0agent\webstudio.py" %*
if errorlevel 1 pause
