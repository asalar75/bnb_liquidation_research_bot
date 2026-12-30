@echo off
setlocal enabledelayedexpansion
cd /d "%~dp0"
set "ROOT=%~dp0.."

echo Building RasadBin Desktop...
echo Root: %ROOT%

pip install pyinstaller || (echo ERROR: pip install failed & pause & exit /b 1)

set "ICON_FLAG="
if exist "%ROOT%\resources\icons\app.ico" (
    set "ICON_FLAG=--icon=%ROOT%\resources\icons\app.ico"
) else (
    echo Note: app.ico not found; building without icon.
)

pyinstaller --onefile --windowed ^
    --name RasadBin ^
    %ICON_FLAG% ^
    --distpath "%ROOT%\dist" ^
    --workpath "%ROOT%\build\work" ^
    --specpath "%ROOT%\build" ^
    --add-data "%ROOT%\resources;resources" ^
    --add-data "%ROOT%\config;config" ^
    --hidden-import PySide6.QtCore ^
    --hidden-import PySide6.QtGui ^
    --hidden-import PySide6.QtWidgets ^
    --hidden-import requests ^
    --hidden-import matplotlib ^
    "%ROOT%\main.py"

if errorlevel 1 (
    echo ERROR: PyInstaller build failed
    pause
    exit /b 1
)

echo Build complete. Output: %ROOT%\dist\RasadBin.exe
pause
