@echo off
title TG-MT5 Copier [DEV]
echo ================================================
echo   TG-MT5 Signal Copier - DEV MODE
echo ================================================
echo   Backend:   http://localhost:8001
echo   Frontend:  http://localhost:5173  (hot reload)
echo ================================================

start "Backend" cmd /k "cd /d "%~dp0backend" && python -m uvicorn main:app --host 0.0.0.0 --port 8001 --reload"
timeout /t 3 /nobreak >nul
start "Frontend" cmd /k "cd /d "%~dp0frontend" && npm run dev"
timeout /t 4 /nobreak >nul
start http://localhost:5173
