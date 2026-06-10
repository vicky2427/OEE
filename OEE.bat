@echo off
title OEE Management System Launcher
:: Change the directory to the location of this script
cd /d "%~dp0"

echo Checking for virtual environment...
if exist venv\Scripts\activate (
    echo Activating Virtual Environment...
    call venv\Scripts\activate
) else (
    echo [WARNING] Virtual environment not found. Running with system Python.
)

echo.
echo Launching Digital Twin Information System...
echo Please do not close this window while using the app.
echo.

:: Run the streamlit application
python -m streamlit run app.py

pause