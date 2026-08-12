@echo off
title Easy-Finance
echo Starting Easy-Finance...
echo (First run builds the app and can take a few minutes. After that, this is fast.)
echo.

docker compose up -d --build
if errorlevel 1 (
    echo.
    echo Something went wrong starting Easy-Finance.
    echo Make sure Docker Desktop is installed and running, then try again.
    pause
    exit /b 1
)

echo.
echo Easy-Finance is running. Opening it in your browser...
timeout /t 3 /nobreak >nul
start http://localhost

echo.
echo You can close this window -- Easy-Finance keeps running in the background.
echo To stop it later, double-click "Stop Easy-Finance.bat".
pause
