@echo off
cd /d "%~dp0"
call age.cmd lobby
if errorlevel 1 pause
