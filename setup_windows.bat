@echo off
setlocal EnableExtensions
title Equity Valuation Framework - one-time setup
cd /d "%~dp0"
set "EVF_HOME=%LOCALAPPDATA%\EquityValuationFramework"
set "VENV=%EVF_HOME%\venv"
set "VPY=%VENV%\Scripts\python.exe"

echo.
echo  Equity Valuation Framework - one-time setup
echo  ============================================
echo  This puts a private copy of the app's libraries in:
echo     %VENV%
echo  It does not change other programs. Running this file again is safe.
echo.

rem ---- 1. Find Python 3.10 or newer. The Microsoft Store "python" placeholder is ignored.
set "PY="
py -3.12 -c "import sys" >nul 2>&1 && set "PY=py -3.12"
if not defined PY py -3 -c "import sys; sys.exit(0 if sys.version_info >= (3,10) else 1)" >nul 2>&1 && set "PY=py -3"
if not defined PY python -c "import sys; sys.exit(0 if sys.version_info >= (3,10) else 1)" >nul 2>&1 && set "PY=python"
if not defined PY if exist "%LOCALAPPDATA%\Programs\Python\Python312\python.exe" set PY="%LOCALAPPDATA%\Programs\Python\Python312\python.exe"
if defined PY goto :have_python

echo  Python 3.10 or newer was not found on this computer.
where winget >nul 2>&1
if errorlevel 1 goto :manual_python
echo.
echo  This file can install Python 3.12 for your Windows user with winget (Microsoft's installer).
echo  winget will show Python's licence terms and ask you to accept them.
choice /C YN /M " Install Python 3.12 now"
if errorlevel 2 goto :manual_python
winget install --id Python.Python.3.12 -e --scope user
if exist "%LOCALAPPDATA%\Programs\Python\Python312\python.exe" (
    set PY="%LOCALAPPDATA%\Programs\Python\Python312\python.exe"
    goto :have_python
)
echo.
echo  Python was installed, but this window cannot see it yet.
echo  Close this window and double-click setup_windows.bat again.
goto :end_fail

:manual_python
echo.
echo  Please install Python 3.12 from https://www.python.org/downloads/windows/
echo  (tick "Add python.exe to PATH" in the installer), then run this file again.
goto :end_fail

:have_python
echo  [1/3] Using Python:
%PY% --version

rem ---- 2. Create the private environment (once)
if exist "%VPY%" (
    echo  [2/3] Private environment already exists - reusing it.
    goto :install
)
echo  [2/3] Creating the private environment...
%PY% -m venv "%VENV%"
if exist "%VPY%" goto :install
echo        Standard method failed; trying the fallback method...
%PY% -m venv --without-pip "%VENV%"
if not exist "%VPY%" goto :fail

rem ---- 3. Install the libraries listed in requirements.txt
:install
echo  [3/3] Installing libraries (first time: a few minutes)...
"%VPY%" -m pip --version >nul 2>&1
if errorlevel 1 goto :pip_fallback
"%VPY%" -m pip install --disable-pip-version-check -r requirements.txt -r requirements-dev.txt
if errorlevel 1 goto :fail
goto :check
:pip_fallback
%PY% -m pip --python "%VPY%" install --disable-pip-version-check -r requirements.txt -r requirements-dev.txt
if errorlevel 1 goto :fail

:check
"%VPY%" -c "import streamlit, pandas, yaml, openpyxl, fpdf; print('  Libraries OK (Streamlit ' + streamlit.__version__ + ')')"
if errorlevel 1 goto :fail
echo.
echo  ============================================
echo  Setup complete. Double-click run_app.bat to start the app.
echo  ============================================
echo.
pause
exit /b 0

:fail
echo.
echo  Setup did not finish. Scroll up for the first error message.
echo  Common causes: no internet connection, or a company firewall blocking pypi.org.
:end_fail
echo.
pause
exit /b 1
