@echo off
REM Sube esta carpeta como actualizacion del mod en Steam Workshop (id 3391782739).
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0tools\publish_workshop.ps1" %*
pause
