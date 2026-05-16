@echo off
setlocal
cd /d "%~dp0"

where python >nul 2>&1
if errorlevel 1 (
    echo Python is not on PATH. Install Python 3.9+ and re-run.
    pause
    exit /b 1
)

if not exist "venv\Scripts\python.exe" (
    echo Creating virtual environment...
    python -m venv venv
    if errorlevel 1 (
        echo Failed to create venv.
        pause
        exit /b 1
    )
)

echo Installing/updating dependencies (first run takes ~1 min)...
"venv\Scripts\python.exe" -m pip install --upgrade pip --quiet --disable-pip-version-check
"venv\Scripts\python.exe" -m pip install --upgrade -r requirements.txt --quiet --disable-pip-version-check
if errorlevel 1 (
    echo Dependency install failed.
    pause
    exit /b 1
)

echo.
echo Starting server at http://127.0.0.1:5000
echo (the browser will open automatically once the server is ready)
echo Press Ctrl+C to stop.
echo.
"venv\Scripts\python.exe" app.py

echo.
echo Server stopped.
pause
