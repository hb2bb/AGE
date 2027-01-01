@echo off
cd /d "%~dp0"
call age.cmd play ember-patrol
if errorlevel 1 pause
