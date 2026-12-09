@echo off
setlocal
title Equity Valuation Framework
cd /d "%~dp0"
set "VPY=%LOCALAPPDATA%\EquityValuationFramework\venv\Scripts\python.exe"
if not exist "%VPY%" (
    echo.
    echo  The app is not set up yet. Double-click setup_windows.bat first.
    echo.
    pause
    exit /b 1
)
echo.
echo  Starting the Equity Valuation Framework...
echo  Your browser will open at http://localhost:8501 in a few seconds.
echo.
echo  Keep this window open while you use the app.
echo  To stop the app, close this window.
echo  (If you see "Port 8501 is already in use", the app is already running: just use the browser tab.)
echo.
rem Open the browser after a short delay, in the background
start "" /b cmd /c "ping -n 5 127.0.0.1 >nul & start "" http://localhost:8501"
"%VPY%" -m streamlit run app.py --server.headless true --server.port 8501
echo.
pause
