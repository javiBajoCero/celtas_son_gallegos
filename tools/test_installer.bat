@echo off
REM Tests install_mod.bat on a fake game folder in %TEMP%. Your real game is not touched.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0test_installer.ps1"
pause
