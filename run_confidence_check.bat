@echo off
setlocal
title Equity Valuation Framework - management confidence model check
cd /d "%~dp0"
set "VPY=%LOCALAPPDATA%\EquityValuationFramework\venv\Scripts\python.exe"
if not exist "%VPY%" (
    echo  The app is not set up yet. Double-click setup_windows.bat first.
    pause
    exit /b 1
)
echo.
echo  Scoring the labelled practice answers and the fictional sample earnings call...
echo  ----------------------------------------------------------------------------
"%VPY%" tools\run_confidence_check.py 2>nul
echo.
if errorlevel 1 (
    echo  The model fell below its quality bar. Open docs\10_confidence_model_results.md for the detail.
) else (
    echo  Check passed. Every score and its parts: docs\10_confidence_model_results.md
)
echo.
pause
