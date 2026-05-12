@echo off
setlocal
cd /d "%~dp0"

echo ============================================================
echo SmartBoard Local Vision Controller - Build EXE
echo ============================================================

echo [1/5] Creating virtual environment...
py -3 -m venv .venv 2>NUL
if errorlevel 1 (
    python -m venv .venv
)
if errorlevel 1 (
    echo ERROR: Python is not available. Install Python 3.10+ and try again.
    pause
    exit /b 1
)

echo [2/5] Activating virtual environment...
call .venv\Scripts\activate.bat
if errorlevel 1 (
    echo ERROR: Could not activate virtual environment.
    pause
    exit /b 1
)

echo [3/5] Installing dependencies...
python -m pip install --upgrade pip
pip install -r requirements.txt
pip install pyinstaller
if errorlevel 1 (
    echo ERROR: Dependency installation failed.
    pause
    exit /b 1
)

echo [4/5] Cleaning previous build...
if exist build rmdir /s /q build
if exist dist rmdir /s /q dist

echo [5/5] Building executable folder...
pyinstaller --noconfirm SmartBoard.spec
if errorlevel 1 (
    echo ERROR: Build failed.
    pause
    exit /b 1
)

echo.
echo ============================================================
echo Build completed.
echo Executable:
echo   %CD%\dist\SmartBoard\SmartBoard.exe
echo ============================================================
echo.
pause
