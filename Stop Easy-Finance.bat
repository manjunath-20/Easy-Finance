@echo off
title Easy-Finance
echo Stopping Easy-Finance...
docker compose down
echo.
echo Stopped. Your data (customers, loans, payments) is safe and will be
echo there next time you run "Start Easy-Finance.bat".
pause
