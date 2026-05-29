@echo off
title Building TG-MT5 Copier...
echo ================================================
echo   Building TG-MT5 Copier Windows App
echo ================================================

echo [1/4] Installing build tools...
pip install pyinstaller -q

echo [2/4] Building React frontend...
cd /d "%~dp0frontend"
call npm install --silent 2>nul
call npm run build

echo [3/4] Running PyInstaller...
cd /d "%~dp0backend"
pyinstaller TGCopier.spec --clean --noconfirm

echo [4/4] Copying data files...
if exist "%~dp0backend\data\settings.json" (
    copy /y "%~dp0backend\data\settings.json" "%~dp0backend\dist\TGCopier\data\" >nul
    echo   Copied settings.json
)
if exist "%~dp0backend\data\channels.json" (
    copy /y "%~dp0backend\data\channels.json" "%~dp0backend\dist\TGCopier\data\" >nul
    echo   Copied channels.json
)
if exist "%~dp0backend\session_copier.session" (
    copy /y "%~dp0backend\session_copier.session" "%~dp0backend\dist\TGCopier\" >nul
    echo   Copied Telegram session
)

echo [5/5] Done!
echo.
echo ================================================
echo   Output folder:  backend\dist\TGCopier\
echo   Share the entire TGCopier\ folder OR
echo   zip it and send the zip.
echo.
echo   Recipient runs:  TGCopier\TGCopier.exe
echo   Source code:     NOT included, NOT visible
echo ================================================
echo.
pause
