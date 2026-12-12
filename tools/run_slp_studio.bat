@echo off
REM Starts SLP Studio (graphics viewer/editor). Installs Pillow the first time if needed.
setlocal
cd /d "%~dp0"

set "PY="
where py >nul 2>nul && set "PY=py -3"
if not defined PY (where python >nul 2>nul && set "PY=python")
if not defined PY (
    echo Python 3 is not installed. Get it from https://www.python.org/downloads/
    echo and tick "Add python.exe to PATH" during setup.
    pause
    exit /b 1
)

%PY% -c "import PIL" >nul 2>nul || (
    echo Installing Pillow ^(image library^) ...
    %PY% -m pip install --user pillow || (echo Could not install Pillow. & pause & exit /b 1)
)

%PY% slp_studio.py %*
if errorlevel 1 pause
