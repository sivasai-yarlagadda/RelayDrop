@echo off
title RelayDrop Server
cd /d "%~dp0"

where py >nul 2>nul
if %errorlevel%==0 (
    py -3 server.py
    goto :end
)

where python >nul 2>nul
if %errorlevel%==0 (
    python server.py
    goto :end
)

echo [ERROR] Python 3 was not found on this PC.
echo Please install Python 3 from https://www.python.org/downloads/ (check "Add Python to PATH").
pause
exit /b 1

:end
echo.
pause
