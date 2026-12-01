@echo off
cd /d "%~dp0"

echo ==========================================
echo Environmental Monitor - First Time Setup
echo ==========================================
echo.

where py >nul 2>nul
if %errorlevel% neq 0 (
    echo Python was not found.
    echo Install Python 3.10 or newer, then run this file again.
    pause
    exit /b 1
)

if not exist ".venv" (
    echo Creating virtual environment...
    py -m venv .venv
)

echo Activating virtual environment...
call .venv\Scripts\activate.bat

echo Installing required packages...
python -m pip install --upgrade pip
pip install -r requirements.txt

echo.
echo ==========================================
echo Setup completed.
echo You can now run run_app.bat
echo ==========================================
pause
