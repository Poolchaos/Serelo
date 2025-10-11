@echo off
setlocal

:: Check if venv exists, create if missing
if not exist "venv\Scripts\activate.bat" (
    echo Creating new virtual environment...
    python -m venv venv
)

:: Detect if running in PowerShell
where powershell >nul 2>&1 && set POWERSHELL_CONTEXT=1 || set POWERSHELL_CONTEXT=0

:: Different activation paths for PowerShell vs CMD
if %POWERSHELL_CONTEXT%==1 (
    echo Activating for PowerShell...
    powershell -NoProfile -ExecutionPolicy Bypass -NoExit -Command "& { . .\venv\Scripts\Activate.ps1 }"
    
    if %errorlevel% neq 0 (
        echo [ERROR] Failed to activate venv in PowerShell.
        exit /b 1
    )
) else (
    echo Activating for CMD...
    call venv\Scripts\activate.bat
    
    if %errorlevel% neq 0 (
        echo [ERROR] Failed to activate venv in CMD.
        exit /b 1
    )
)

:: Final verification
python -c "print('Virtual environment activated successfully!')" || (
    echo [ERROR] Python environment activation failed!
    exit /b 1
)

echo [INFO] Virtual environment successfully activated.
