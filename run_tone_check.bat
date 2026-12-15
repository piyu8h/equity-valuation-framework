@echo off
setlocal
title Equity Valuation Framework - tone model and combined view check
cd /d "%~dp0"
set "VPY=%LOCALAPPDATA%\EquityValuationFramework\venv\Scripts\python.exe"
if not exist "%VPY%" (
    echo  The app is not set up yet. Double-click setup_windows.bat first.
    pause
    exit /b 1
)
echo.
echo  Scoring the labelled tone answers, the sample call and the combined-view example...
echo  ----------------------------------------------------------------------------
"%VPY%" tools\run_tone_check.py 2>nul
echo.
if errorlevel 1 (
    echo  The model fell below its quality bar. Open docs\13_tone_and_combined_results.md for the detail.
) else (
    echo  Check passed. Every score and its parts: docs\13_tone_and_combined_results.md
)
echo.
pause
