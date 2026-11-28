@echo off
cd /d "%~dp0"
title ORBIT 53

echo =====================================
echo             ORBIT 53
echo       Wireless Mobile Control Center
echo =====================================
echo.

where py >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python launcher was not found.
    echo Install Python 3.12 and try again.
    pause
    exit /b 1
)

py -3.12 --version
if errorlevel 1 (
    echo ERROR: Python 3.12 is not available.
    pause
    exit /b 1
)

py -3.12 -c "import PySide6" >nul 2>&1
if errorlevel 1 (
    echo PySide6 is missing. Installing project requirements...
    py -3.12 -m pip install -r requirements.txt
    if errorlevel 1 (
        echo ERROR: Dependency installation failed.
        pause
        exit /b 1
    )
)

echo Starting ORBIT 53...
py -3.12 "%~dp0ORBIT53_Dashboard.py"

if errorlevel 1 (
    echo.
    echo ORBIT 53 closed with an error.
    pause
)
