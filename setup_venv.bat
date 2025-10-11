@echo off
setlocal enabledelayedexpansion

:: Show current directory for debugging
echo [DEBUG] Current directory: %cd%

:: Check if venv exists - using activate_venv.bat logic is better
:: This script assumes activate_venv.bat was run first or venv is active.
if defined VIRTUAL_ENV goto VenvActive
echo [WARNING] Virtual environment not detected as active. Attempting activation...
call .\activate_venv.bat
if !ERRORLEVEL! neq 0 (
    echo [ERROR] Failed to activate virtual environment. Cannot proceed with setup.
    goto EndScriptError
)
if not defined VIRTUAL_ENV (
     echo [ERROR] Activation script ran but VIRTUAL_ENV is still not set. Setup cannot continue.
     goto EndScriptError
)
 echo [INFO] Virtual environment activated by setup script.
:VenvActive

:: New --clean argument handling
if not "%1"=="--clean" goto SkipClean
echo [INFO] Performing clean install...
echo [INFO] Deactivating current environment (if active) before removal...
call venv\Scripts\deactivate.bat 2>nul

if not exist "venv\" goto VenvAlreadyClean
echo [INFO] Removing existing venv directory...
rmdir /s /q "venv"
if !ERRORLEVEL! neq 0 (
     echo [ERROR] Failed to remove venv directory. Please remove manually.
     goto EndScriptError
)
:VenvAlreadyClean

:: Re-create and activate after clean
echo [INFO] Re-creating virtual environment...
python -m venv venv
if !ERRORLEVEL! neq 0 (
     echo [ERROR] Failed to create new venv.
     goto EndScriptError
)
echo [INFO] Activating new environment...
call .\activate_venv.bat
 if !ERRORLEVEL! neq 0 (
     echo [ERROR] Failed to activate new virtual environment after clean.
     goto EndScriptError
 )
:SkipClean

:: Confirm we're using the virtual environment's Python
echo [INFO] Verifying Python environment...
python -c "import sys; print(f'[INFO] Using Python: {sys.executable}')"
if !ERRORLEVEL! neq 0 (
    echo [ERROR] Python is not available in the activated environment!
    goto EndScriptError
)

:: Upgrade pip
echo [INFO] Upgrading pip...
python -m pip install --upgrade pip
if !ERRORLEVEL! neq 0 (
     echo [WARNING] Failed to upgrade pip. Continuing...
) else (
     echo [INFO] Pip upgraded successfully.
)

@REM :: Install dependencies from root requirements.txt
@REM echo [DEBUG] Checking for root requirements.txt (.\requirements.txt)...
@REM if not exist ".\requirements.txt" goto SkipRootReqs
@REM echo [INFO] Installing dependencies from root requirements.txt...
@REM pip install -r ".\requirements.txt"
@REM if !ERRORLEVEL! neq 0 (
@REM     echo [ERROR] Failed to install dependencies from root requirements.txt. Check the file and logs.
@REM     goto EndScriptError
@REM )
@REM echo [INFO] Root dependencies installed successfully.
@REM goto CheckBackendReqs
@REM :SkipRootReqs
@REM echo [WARNING] No root requirements.txt found - skipping.

:CheckBackendReqs
:: Install dependencies from backend requirements.txt
echo [DEBUG] Checking for backend requirements.txt (.\backend\requirements.txt)...
if not exist ".\backend\requirements.txt" goto SkipBackendReqs
echo [INFO] Installing dependencies from backend\requirements.txt...
pip install -r ".\backend\requirements.txt"
if !ERRORLEVEL! neq 0 (
    echo [ERROR] Failed to install dependencies from backend\requirements.txt. Check the file and logs.
    goto EndScriptError
)
echo [INFO] Backend dependencies installed successfully.
goto FinalSuccess
:SkipBackendReqs
echo [WARNING] No backend\requirements.txt found - skipping.

:FinalSuccess
echo [SUCCESS] Setup complete. Dependencies installed.
exit /b 0

:EndScriptError
echo [!] Script terminated due to error.
exit /b 1