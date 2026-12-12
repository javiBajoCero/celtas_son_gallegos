@echo off
REM Celtas son Gallegos - installer menu for Age of Empires II HD.
REM Backs up every original game file before replacing it, so you can uninstall any time.
REM Usage:  install_mod.bat                 (menu)
REM         install_mod.bat install          (or: uninstall / status)
REM         install_mod.bat auto %%command%%   (Steam launch option: install quietly, then start the game)
setlocal
cd /d "%~dp0"
if /i "%~1"=="auto" goto auto
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0tools\installer.ps1" %*
if errorlevel 1 pause
if not "%~1"=="" pause
exit /b

:auto
powershell -NoProfile -ExecutionPolicy Bypass -WindowStyle Minimized -File "%~dp0tools\installer.ps1" auto
shift
set "GAMEDIR=%~dp1"
set "GAME="
:collect
if "%~1"=="" goto launch
set GAME=%GAME% %1
shift
goto collect
:launch
if defined GAME start "" /D "%GAMEDIR%" %GAME%
exit /b
