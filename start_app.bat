@echo off
setlocal

:: Auto-activate venv if not active
if not defined VIRTUAL_ENV (
    echo [INFO] Activating virtual environment...
    call "%~dp0.venv\Scripts\activate.bat"
    if %ERRORLEVEL% neq 0 (
        echo [ERROR] Failed to activate venv.
        pause
        exit /b 1
    )
     if not defined VIRTUAL_ENV (
         echo [ERROR] Activation script ran but VIRTUAL_ENV is still not set. Cannot start app.
         pause
         exit /b 1
    )
    echo [INFO] Virtual environment activated.
) else (
    echo [INFO] Virtual environment already active.
)


:: Check for backend main.py
if not exist "%~dp0backend\app\main.py" (
    echo [ERROR] backend\app\main.py not found in: %cd%\backend\app
    pause
    exit /b 1
)

:: Change to backend directory for proper module resolution
cd /d "%~dp0backend"

:: Run the backend API application
echo [INFO] Starting FastAPI backend application (uvicorn)...
echo [INFO] Backend running at: http://localhost:8000
echo [INFO] API docs available at: http://localhost:8000/docs
echo [INFO] Press Ctrl+C to stop the server
echo.
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

if %ERRORLEVEL% neq 0 (
    echo [ERROR] Backend application failed to start. Check logs above.
    pause
    exit /b 1
)

echo [INFO] Backend server stopped.

endlocal