@echo off
setlocal
set "PY=%~dp0.tools\runtime\python.exe"
if not exist "%PY%" set "PY=python"
"%PY%" "%~dp0agent\age.py" %*
exit /b %errorlevel%
