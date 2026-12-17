@echo off
setlocal
cd /d "%~dp0"

where python >nul 2>nul
if errorlevel 1 (
    echo Python 3.10 or newer is required.
    echo Install Python from https://www.python.org/downloads/ and try again.
    pause
    exit /b 1
)

python -c "import sys; raise SystemExit(sys.version_info < (3, 10))"
if errorlevel 1 (
    echo Python 3.10 or newer is required.
    pause
    exit /b 1
)

python -c "import supabase, win32com.client" >nul 2>nul
if errorlevel 1 (
    echo Installing the Remote PPT helper dependencies...
    python -m pip install -r requirements-remote-ppt.txt
    if errorlevel 1 (
        echo Dependency installation failed.
        pause
        exit /b 1
    )
)

python RemotePPTHost.py
if errorlevel 1 pause
