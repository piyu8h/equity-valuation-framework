@echo off
setlocal
title Equity Valuation Framework - automated tests
cd /d "%~dp0"
set "VPY=%LOCALAPPDATA%\EquityValuationFramework\venv\Scripts\python.exe"
if not exist "%VPY%" (
    echo  The app is not set up yet. Double-click setup_windows.bat first.
    pause
    exit /b 1
)
echo.
echo  Part 1 of 2: unit tests (formulas, method engine, reset, exports, every screen)
echo  ------------------------------------------------------------------------------
"%VPY%" -m pytest tests -q -p no:cacheprovider
set "UNIT=%ERRORLEVEL%"
echo.
echo  Part 2 of 2: the five Stage 5 scenarios, run through the app with a reset between each
echo  ------------------------------------------------------------------------------
"%VPY%" tools\run_scenarios.py 2>nul
set "SCEN=%ERRORLEVEL%"
echo.
if "%UNIT%%SCEN%"=="00" (
    echo  ALL TESTS PASSED. Details: docs\05_scenario_test_results.md
) else (
    echo  SOME TESTS FAILED. Scroll up for the details, or open docs\05_scenario_test_results.md
)
echo.
pause
