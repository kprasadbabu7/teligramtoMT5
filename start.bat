@echo off
title TG-MT5 Copier
echo ================================================
echo   TG-MT5 Signal Copier
echo ================================================

echo [1/3] Installing Python dependencies...
cd /d "%~dp0backend"
pip install -r requirements.txt -q

echo [2/3] Building frontend...
cd /d "%~dp0frontend"
call npm install --silent 2>nul
call npm run build

echo [3/3] Starting server...
cd /d "%~dp0backend"
start "TG-MT5 Server" python -m uvicorn main:app --host 0.0.0.0 --port 8001

:: Wait for server to be ready
timeout /t 4 /nobreak >nul

:: Start tunnel if cloudflared.exe exists
if exist "%~dp0cloudflared.exe" (
    echo.
    echo ================================================
    echo   Starting Cloudflare Tunnel...
    echo   Your public URL will appear below.
    echo   Share that URL - visitors see the dashboard.
    echo   They cannot see your files or code.
    echo ================================================
    echo.
    "%~dp0cloudflared.exe" tunnel --url http://localhost:8001
) else (
    echo.
    echo ================================================
    echo   Local:  http://localhost:8001
    echo.
    echo   To get a public URL, download cloudflared.exe
    echo   from github.com/cloudflare/cloudflared/releases
    echo   and place it in this folder, then restart.
    echo ================================================
    echo.
    pause
)
