@echo off
echo ============================================
echo   TG-MT5 Signal Copier - Starting...
echo ============================================

:: Check Python
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python not found. Install Python 3.11+ first.
    pause
    exit /b 1
)

:: Check Node
node --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Node.js not found. Install Node.js 18+ first.
    pause
    exit /b 1
)

:: Setup backend
cd backend
if not exist ".env" (
    echo Creating .env from example...
    copy .env.example .env
    echo IMPORTANT: Edit backend\.env with your Telegram and MT5 credentials!
    notepad .env
)

if not exist "venv" (
    echo Creating Python virtual environment...
    python -m venv venv
)

call venv\Scripts\activate
echo Installing Python dependencies...
pip install -r requirements.txt -q

echo Starting backend (port 8000)...
start "TG-MT5 Backend" cmd /k "cd /d %~dp0backend && venv\Scripts\activate && python main.py"

:: Setup frontend
cd ..\frontend
if not exist "node_modules" (
    echo Installing frontend dependencies...
    npm install
)

echo Starting frontend (port 5173)...
start "TG-MT5 Frontend" cmd /k "cd /d %~dp0frontend && npm run dev"

echo.
echo ============================================
echo   Backend:  http://localhost:8000
echo   Frontend: http://localhost:5173
echo   API Docs: http://localhost:8000/docs
echo ============================================
timeout /t 3
start http://localhost:5173
