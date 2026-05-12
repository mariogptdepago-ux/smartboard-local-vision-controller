@echo off
setlocal
cd /d "%~dp0"

echo ============================================================
echo SmartBoard - Experimental single-file EXE build
echo ============================================================
echo This mode packs web/config resources inside one EXE. The app will
copy settings.json beside the EXE at first run so it can remain editable.
echo For classroom use, build_exe.bat is usually more robust.
echo ============================================================

py -3 -m venv .venv 2>NUL
if errorlevel 1 python -m venv .venv
call .venv\Scripts\activate.bat
python -m pip install --upgrade pip
pip install -r requirements.txt
pip install pyinstaller

if exist build rmdir /s /q build
if exist dist rmdir /s /q dist

pyinstaller --noconfirm --onefile --console --name SmartBoard ^
  --add-data "web;web" ^
  --add-data "config;config" ^
  --add-data "docs;docs" ^
  main.py

if errorlevel 1 (
    echo ERROR: Build failed.
    pause
    exit /b 1
)

echo.
echo Single-file executable:
echo   %CD%\dist\SmartBoard.exe
echo.
pause
