@echo off
setlocal
title Equity Valuation Framework - use-case audit
cd /d "%~dp0"
set "VPY=%LOCALAPPDATA%\EquityValuationFramework\venv\Scripts\python.exe"
if not exist "%VPY%" (
    echo  The app is not set up yet. Double-click setup_windows.bat first.
    pause
    exit /b 1
)
echo.
echo  Running the ten audit use cases through the app (about 30 seconds)...
echo  ----------------------------------------------------------------------
"%VPY%" tools\audit_use_cases.py 2>nul
echo.
if errorlevel 1 (
    echo  Some checks did not pass. Open docs\08_use_case_audit.md for what each open finding means,
    echo  and docs\08_use_case_audit_results.md for the check-by-check detail.
) else (
    echo  Every use-case check passed. Detail: docs\08_use_case_audit_results.md
)
echo.
pause
