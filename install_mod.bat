@echo off
REM Celtas son Gallegos - installer menu for Age of Empires II HD.
REM Backs up every original game file before replacing it, so you can uninstall any time.
REM Usage:  install_mod.bat            (menu)
REM         install_mod.bat install    (or: uninstall / status)
setlocal
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0tools\installer.ps1" %*
if errorlevel 1 pause
if not "%~1"=="" pause
