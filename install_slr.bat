@echo off
echo ===================================================
echo     Sign Language Recognition System Setup
echo ===================================================

echo.
echo [1/3] Creating Python Virtual Environment (slr_env)...
python -m venv slr_env
if %errorlevel% neq 0 (
    echo [ERROR] Failed to create virtual environment. Is Python installed?
    pause
    exit /b %errorlevel%
)

echo.
echo [2/3] Activating Virtual Environment...
call slr_env\Scripts\activate.bat

echo.
echo [3/3] Installing Dependencies...
pip install -r requirements.txt
if %errorlevel% neq 0 (
    echo [ERROR] Failed to install requirements.
    pause
    exit /b %errorlevel%
)

echo.
echo ===================================================
echo   Setup Complete Successfully!
echo ===================================================
echo.
echo Next Steps:
echo 1. Activate the environment:    call slr_env\Scripts\activate.bat
echo 2. Run Data Collection:         python collect_data.py
echo 3. Train your Model:            python train_model.py
echo 4. Run Web Dashboard Server:    python slr_server.py
echo ===================================================
pause
