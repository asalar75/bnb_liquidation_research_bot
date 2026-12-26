
@echo off
setlocal

cd /d "%~dp0"

if not exist "logs" mkdir "logs"

for /f %%i in ('powershell -NoProfile -Command "Get-Date -Format yyyy-MM-dd_HH-mm-ss"') do set "STAMP=%%i"

set "LOGFILE=logs\session_%STAMP%.log"

echo ======================================== > "%LOGFILE%"
echo PROJECT COMMAND REPORT >> "%LOGFILE%"
echo Started: %DATE% %TIME% >> "%LOGFILE%"
echo Directory: %CD% >> "%LOGFILE%"
echo ======================================== >> "%LOGFILE%"

echo.
echo Logging enabled.
echo Report: %LOGFILE%
echo.

:MENU
echo.
set "CMDLINE="
set /p "CMDLINE=Enter command (EXIT to quit): "

if /i "%CMDLINE%"=="EXIT" goto END
if not defined CMDLINE goto MENU

echo. >> "%LOGFILE%"
echo [%DATE% %TIME%] COMMAND: %CMDLINE% >> "%LOGFILE%"
echo ---------------------------------------- >> "%LOGFILE%"

call %CMDLINE% >> "%LOGFILE%" 2>&1

echo Exit code: %ERRORLEVEL% >> "%LOGFILE%"
echo ---------------------------------------- >> "%LOGFILE%"

echo Command completed. Output saved.

goto MENU

:END
echo. >> "%LOGFILE%"
echo Ended: %DATE% %TIME% >> "%LOGFILE%"
echo Logging stopped. Report saved: %LOGFILE%

endlocal
