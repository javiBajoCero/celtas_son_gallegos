@echo off
REM Restores the original Age of Empires II HD files that install_mod.bat backed up.
setlocal
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0tools\installer.ps1" uninstall
pause
