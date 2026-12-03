@echo off
title RelayDrop - Allow Windows Firewall Port
set /p PORT=Enter RelayDrop port number to allow [press Enter for 8000]: 
if "%PORT%"=="" set PORT=8000
echo.
echo Adding Windows Firewall inbound rule for RelayDrop (Port %PORT%, Private & Domain networks)...
echo (If you see "Access is denied", right-click this file and choose "Run as administrator".)
echo.
netsh advfirewall firewall delete rule name="RelayDrop (Port %PORT%)" >nul 2>nul
netsh advfirewall firewall add rule name="RelayDrop (Port %PORT%)" dir=in action=allow protocol=TCP localport=%PORT% profile=private,domain
echo.
if %errorlevel%==0 (
    echo [OK] Firewall rule added for port %PORT%! Other devices on your Wi-Fi and LAN can now connect.
) else (
    echo [FAILED] Please right-click allow_firewall.bat and select "Run as administrator".
)
echo.
pause
