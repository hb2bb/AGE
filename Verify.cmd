@echo off
cd /d "%~dp0"
call age.cmd check
if errorlevel 1 goto fail
for %%G in (beat-boxing ember-patrol fox-garden moon-garden neon-watch nova-rush rain-guard star-drift moon-draw sky-forge spark-trail tide-watch star-candy iron-dawn sky-reef) do (
 call age.cmd test %%G
 if errorlevel 1 goto fail
)
echo All 15 sample replays passed.
if not "%~1"=="--no-pause" pause
exit /b 0
:fail
echo Verification failed.
if not "%~1"=="--no-pause" pause
exit /b 1
