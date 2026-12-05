@echo off
title RelayDrop v2 - Docker Launcher
cd /d "%~dp0"

docker info >nul 2>nul
if %errorlevel% neq 0 (
    echo [ERROR] Docker Desktop is not running.
    echo Please open Docker Desktop, wait until it says "Engine running", and run start_docker.bat again.
    echo.
    pause
    exit /b 1
)

set /p RELAYDROP_PORT=Enter Docker port number [press Enter for 8000]: 
if "%RELAYDROP_PORT%"=="" set RELAYDROP_PORT=8000

for /f "usebackq delims=" %%i in (`powershell -NoProfile -Command "$ips = Get-NetIPAddress -AddressFamily IPv4 | Where-Object { $_.InterfaceAlias -notmatch 'vEthernet|VMware|VirtualBox|Loopback|Bluetooth|WSL|Docker|Tailscale|ZeroTier' -and $_.IPAddress -notlike '127.*' -and $_.IPAddress -notlike '169.254.*' } | ForEach-Object { $k = if ($_.InterfaceAlias -match 'Wi-Fi|WiFi|Wireless|WLAN') { 'wifi' } else { 'lan' }; "$k`:$($_.IPAddress)" }; ($ips -join ',')"`) do set RELAYDROP_HOST_IPS=%%i

echo.
echo Building and starting RelayDrop in Docker on port %RELAYDROP_PORT%...
docker compose up -d --build
if %errorlevel% neq 0 (
    echo [ERROR] Failed to start Docker container.
    pause
    exit /b 1
)

timeout /t 2 /nobreak >nul
start "" "http://localhost:%RELAYDROP_PORT%"
echo.
echo [OK] RelayDrop Docker container is running at http://localhost:%RELAYDROP_PORT%
echo     Detected Host IPs: %RELAYDROP_HOST_IPS%
echo     To stop it later, run: docker compose down
echo.
pause
