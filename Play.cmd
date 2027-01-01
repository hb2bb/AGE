@echo off
cd /d "%~dp0"
call age.cmd play beat-boxing
if errorlevel 1 pause
