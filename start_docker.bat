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



echo =============================================================

echo   RelayDrop v2 - Docker Launcher

echo =============================================================

echo   [1] Single Container  (Choose Home or Office in browser UI)

echo   [2] Both Simultaneously (Run Home + Office side-by-side)

echo =============================================================

set /p LAUNCH_MODE=Select option [1 or 2, press Enter for 1]: 

if "%LAUNCH_MODE%"=="" set LAUNCH_MODE=1



set RELAYDROP_HOST_IPS=

for /f "usebackq delims=" %%i in (`powershell -NoProfile -EncodedCommand JABiAGEAZAAgAD0AIAAnAHYARQB0AGgAZQByAG4AZQB0ACcALAAnAFYATQB3AGEAcgBlACcALAAnAFYAaQByAHQAdQBhAGwAQgBvAHgAJwAsACcATABvAG8AcABiAGEAYwBrACcALAAnAEIAbAB1AGUAdABvAG8AdABoACcALAAnAFcAUwBMACcALAAnAEQAbwBjAGsAZQByACcALAAnAFQAYQBpAGwAcwBjAGEAbABlACcALAAnAFoAZQByAG8AVABpAGUAcgAnAAoAJABvAHUAdAAgAD0AIABAACgAKQAKAGYAbwByAGUAYQBjAGgAIAAoACQAYQAgAGkAbgAgAEcAZQB0AC0ATgBlAHQASQBQAEEAZABkAHIAZQBzAHMAIAAtAEEAZABkAHIAZQBzAHMARgBhAG0AaQBsAHkAIABJAFAAdgA0ACkAIAB7AAoAIAAgACQAcwBrAGkAcAAgAD0AIAAkAGYAYQBsAHMAZQAKACAAIABmAG8AcgBlAGEAYwBoACAAKAAkAGIAIABpAG4AIAAkAGIAYQBkACkAIAB7AAoAIAAgACAAIABpAGYAIAAoACQAYQAuAEkAbgB0AGUAcgBmAGEAYwBlAEEAbABpAGEAcwAgAC0AbABpAGsAZQAgACIAKgAkAGIAKgAiACkAIAB7ACAAJABzAGsAaQBwACAAPQAgACQAdAByAHUAZQAgAH0ACgAgACAAfQAKACAAIABpAGYAIAAoAC0AbgBvAHQAIAAkAHMAawBpAHAAIAAtAGEAbgBkACAAJABhAC4ASQBQAEEAZABkAHIAZQBzAHMAIAAtAG4AbwB0AGwAaQBrAGUAIAAnADEAMgA3AC4AKgAnACAALQBhAG4AZAAgACQAYQAuAEkAUABBAGQAZAByAGUAcwBzACAALQBuAG8AdABsAGkAawBlACAAJwAxADYAOQAuADIANQA0AC4AKgAnACkAIAB7AAoAIAAgACAAIAAkAGsAIAA9ACAAaQBmACAAKAAkAGEALgBJAG4AdABlAHIAZgBhAGMAZQBBAGwAaQBhAHMAIAAtAG0AYQB0AGMAaAAgACcAVwBpAC0ARgBpAHwAVwBpAEYAaQB8AFcAaQByAGUAbABlAHMAcwB8AFcATABBAE4AJwApACAAewAgACcAdwBpAGYAaQAnACAAfQAgAGUAbABzAGUAIAB7ACAAJwBsAGEAbgAnACAAfQAKACAAIAAgACAAJABvAHUAdAAgACsAPQAgACIAJAB7AGsAfQA6ACQAKAAkAGEALgBJAFAAQQBkAGQAcgBlAHMAcwApACIACgAgACAAfQAKAH0ACgAkAG8AdQB0ACAALQBqAG8AaQBuACAAJwAsACcA`) do set RELAYDROP_HOST_IPS=%%i



if "%LAUNCH_MODE%"=="2" goto :dual_mode



set /p RELAYDROP_PORT=Enter Docker port number [press Enter for 8000]: 

if "%RELAYDROP_PORT%"=="" set RELAYDROP_PORT=8000



echo.

echo Building and starting single RelayDrop container on port %RELAYDROP_PORT%...

docker compose --profile home --profile office down >nul 2>nul

docker rm -f relaydrop relaydrop-home relaydrop-office >nul 2>nul

docker compose up -d --build relaydrop

if %errorlevel% neq 0 (

    echo.

    echo [ERROR] Failed to start Docker container. Check the message above.

    pause

    exit /b 1

)



timeout /t 2 /nobreak >nul

start "" "http://localhost:%RELAYDROP_PORT%"

echo.

echo [OK] RelayDrop is running at http://localhost:%RELAYDROP_PORT%

if not "%RELAYDROP_HOST_IPS%"=="" echo     Detected Host IPs: %RELAYDROP_HOST_IPS%

echo     To stop it later, run: docker compose down

echo.

pause

exit /b 0



:dual_mode

set /p RELAYDROP_HOME_PORT=Enter port for HOME Mode [press Enter for 8000]: 

if "%RELAYDROP_HOME_PORT%"=="" set RELAYDROP_HOME_PORT=8000

set /p RELAYDROP_OFFICE_PORT=Enter port for OFFICE Mode [press Enter for 8080]: 

if "%RELAYDROP_OFFICE_PORT%"=="" set RELAYDROP_OFFICE_PORT=8080



echo.

echo Building and starting HOME (:%RELAYDROP_HOME_PORT%) and OFFICE (:%RELAYDROP_OFFICE_PORT%) simultaneously...

docker compose down >nul 2>nul

docker rm -f relaydrop relaydrop-home relaydrop-office >nul 2>nul

docker compose --profile home --profile office up -d --build relaydrop-home relaydrop-office

if %errorlevel% neq 0 (

    echo.

    echo [ERROR] Failed to start dual Docker containers. Check the message above.

    pause

    exit /b 1

)



timeout /t 2 /nobreak >nul

start "" "http://localhost:%RELAYDROP_HOME_PORT%"

start "" "http://localhost:%RELAYDROP_OFFICE_PORT%"

echo.

echo [OK] Both standalone containers are running simultaneously!

echo     HOME Mode   : http://localhost:%RELAYDROP_HOME_PORT%  (folder: home_data\uploads)

echo     OFFICE Mode : http://localhost:%RELAYDROP_OFFICE_PORT%  (folder: office_data\uploads)

if not "%RELAYDROP_HOST_IPS%"=="" echo     Host IPs    : %RELAYDROP_HOST_IPS%

echo     To stop both: docker compose --profile home --profile office down

echo.

pause

