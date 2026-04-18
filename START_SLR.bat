@echo off
title Sign Language Recognition System
color 0B
echo.
echo  ================================================
echo    SIGN LANGUAGE RECOGNITION SYSTEM
echo  ================================================
echo.
echo  [1/2] Starting AI Backend Server...
start "SLR Backend" cmd /k "cd /d "d:\rupon121\4th semester\AIML\AIML Projects\Real Time AI AIGENT\sign_language" && .\slr_env_py312\Scripts\python.exe slr_server.py"

echo  Waiting for server to start...
timeout /t 4 /nobreak > nul

echo  [2/2] Opening Web Dashboard...
start "SLR Dashboard" cmd /k "cd /d "d:\rupon121\4th semester\AIML\AIML Projects\Real Time AI AIGENT\sign_language\slr_dashboard" && python -m http.server 8002"

timeout /t 2 /nobreak > nul

echo  Opening browser...
start http://localhost:8002

echo.
echo  ================================================
echo    System is running!
echo    Dashboard: http://localhost:8002
echo    API:       http://localhost:8001
echo  ================================================
echo.
echo  Close this window to stop everything.
pause
