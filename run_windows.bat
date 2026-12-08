@echo off
setlocal
cd /d "%~dp0"

where py >nul 2>&1
if not errorlevel 1 (
    py -3 rtuhuss_huss_hustle.py
) else (
    python rtuhuss_huss_hustle.py
)

if errorlevel 1 (
    echo.
    echo The app could not start. Install Python 3.10 or newer with Tcl/Tk enabled.
    echo Then try run_windows.bat again.
    pause
)
endlocal
