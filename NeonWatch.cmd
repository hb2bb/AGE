@echo off
cd /d "%~dp0"
call age.cmd play neon-watch
if errorlevel 1 pause
