@echo off
REM IntelliExtract AI - Automated Setup Script for Windows

echo.
echo ===================================
echo IntelliExtract AI - Setup Script
echo ===================================
echo.

REM Check Python
echo Checking Python...
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python not found. Please install Python 3.9+
    pause
    exit /b 1
)
for /f "tokens=2" %%i in ('python --version 2^>^&1') do set PYTHON_VERSION=%%i
echo OK: Python %PYTHON_VERSION% found

REM Check Node
echo Checking Node.js...
node --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Node.js not found. Please install Node.js 18+
    pause
    exit /b 1
)
for /f %%i in ('node --version') do set NODE_VERSION=%%i
echo OK: Node.js %NODE_VERSION% found

REM Backend Setup
echo.
echo Setting up Backend...
cd backend

if not exist venv (
    echo Creating virtual environment...
    python -m venv venv
)

echo Activating virtual environment...
call venv\Scripts\activate.bat

echo Installing Python dependencies...
python -m pip install --upgrade pip
pip install -r requirements.txt

if not exist .env (
    echo Creating .env file...
    copy .env.example .env
    echo WARNING: Update .env with your GEMINI_API_KEY
)

cd ..

REM Frontend Setup
echo.
echo Setting up Frontend...
cd frontend

echo Installing npm dependencies...
call npm install

if not exist .env.local (
    echo Creating .env.local file...
    copy .env.example .env.local
)

cd ..

echo.
echo ===================================
echo Setup complete!
echo ===================================
echo.
echo Next steps:
echo 1. Edit backend\.env and add your GEMINI_API_KEY
echo 2. Start backend: cd backend ^&^& venv\Scripts\activate.bat ^&^& python -m app.main
echo 3. Start frontend (new terminal): cd frontend ^&^& npm run dev
echo 4. Open http://localhost:5173
echo.
pause
