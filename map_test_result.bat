@echo off
title MAP Test Student Growth Dashboard
echo ===================================================
echo   MAP Test Student Growth Dashboard Launcher
echo ===================================================
echo.

:: Check Python installation
where python >nul 2>nul
if %errorlevel% neq 0 (
    echo [ERROR] Python is not installed or not found in system PATH.
    echo Please install Python 3.11+ and ensure "Add Python to PATH" is checked.
    echo.
    pause
    exit /b 1
)

echo Starting Streamlit Web Server...
echo.

:: Run Streamlit
python -m streamlit run app.py

:: If it fails, try to verify/install dependencies and restart
if %errorlevel% neq 0 (
    echo.
    echo [WARNING] Streamlit failed to launch. Checking required packages...
    echo Installing missing packages (streamlit, pandas, plotly, pypdf, google-generativeai)...
    echo.
    python -m pip install streamlit pandas plotly pypdf google-generativeai
    
    echo.
    echo Restarting Streamlit Web Server...
    echo.
    python -m streamlit run app.py
)

pause
