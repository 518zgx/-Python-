@echo off
chcp 65001 >nul
echo ========================================
echo    Online Exam System - Stop Script
echo ========================================
echo.

REM Find process running on port 5000
echo [1/2] Finding Flask server process...
for /f "tokens=5" %%a in ('netstat -ano ^| findstr :5000 ^| findstr LISTENING') do (
    set "PID=%%a"
)

if defined PID (
    echo [Info] Found Flask server process with PID: %PID%
    echo [2/2] Stopping server...
    taskkill /PID %PID% /F >nul
    if errorlevel 1 (
        echo [Error] Failed to stop server
    ) else (
        echo [Done] Server stopped successfully
    )
) else (
    echo [Info] No Flask server found running on port 5000
)

echo.
echo ========================================
echo    Server status: Stopped

echo ========================================
echo.
pause
