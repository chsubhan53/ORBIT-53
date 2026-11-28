@echo off
title ORBIT 53 Automatic Installer
cd /d "%~dp0"
echo ======================================
echo       ORBIT 53 AUTOMATIC INSTALLER
echo ======================================
echo.
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0Setup-ORBIT53.ps1"
if errorlevel 1 (
    echo.
    echo Setup could not complete. Read the error above.
    pause
)
