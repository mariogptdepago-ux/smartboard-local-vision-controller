@echo off
setlocal
cd /d "%~dp0"

echo ============================================================
echo SmartBoard Local Vision Controller - Local Run
echo ============================================================

if not exist .venv (
    echo Creating virtual environment...
    py -3 -m venv .venv 2>NUL
    if errorlevel 1 python -m venv .venv
)

call .venv\Scripts\activate.bat
python -m pip install --upgrade pip
pip install -r requirements.txt
python main.py
pause
