@echo off
chcp 65001 >nul 2>&1
set PYTHONIOENCODING=utf-8
echo ========================================
echo    Online Exam System - Quick Start
echo ========================================
echo.

if not exist ".venv\Scripts\activate.bat" (
    echo [INFO] Creating virtual environment...
    python -m venv .venv
    echo [OK] Virtual environment created
    echo.
)

echo [1/4] Activating virtual environment...
call .venv\Scripts\activate.bat
echo.

echo [2/4] Checking dependencies...
python -c "import flask" 2>nul
if errorlevel 1 (
    echo [INFO] Installing dependencies...
    pip install -r requirements.txt
    echo [OK] Dependencies installed
) else (
    echo [OK] Dependencies ready
)
echo.

echo [3/4] Starting application server...
echo.
echo ========================================
echo    Server: http://127.0.0.1:5000/
echo    Admin:  admin / admin123
echo ========================================
echo.

start /B python run.py

timeout /t 6 /nobreak >nul

echo [4/4] Opening browser with auto-login...
start http://127.0.0.1:5000/login?username=admin^&password=admin123

echo.
echo [OK] System started successfully!
echo.
pause
