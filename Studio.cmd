@echo off
cd /d "%~dp0"
call age.cmd studio tide-watch --ms 15500
if errorlevel 1 pause
