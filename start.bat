@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo.
echo   ============================================
echo     SkillDock - Local Skill Control Center
echo   ============================================
echo.
where python >nul 2>nul
if errorlevel 1 (
  echo   [ERROR] Python not found in PATH.
  echo   Please install Python 3.9+ from https://www.python.org
  echo.
  pause
  exit /b 1
)
echo   Starting local server on 127.0.0.1 ...
echo   Browser will open automatically. Press Ctrl+C to stop.
echo.
python server.py
echo.
echo   Server stopped.
pause
