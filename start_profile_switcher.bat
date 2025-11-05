@echo off
REM VS Code Profile Switcher Service
REM This script starts the global profile switcher that monitors workspace changes

echo Starting VS Code Global Profile Switcher...
echo This will automatically detect project types and apply appropriate profiles.
echo Press Ctrl+C to stop monitoring.
echo.

cd /d "C:\Users\woody\OneDrive\Documents\AI\Vibe Coding"

REM Install required dependencies
echo Installing dependencies...
"C:/Users/woody/OneDrive/Documents/AI/Vibe Coding/.venv/Scripts/python.exe" -m pip install psutil --quiet

REM Start the global profile switcher
echo Starting profile monitor...
"C:/Users/woody/OneDrive/Documents/AI/Vibe Coding/.venv/Scripts/python.exe" scripts/global_profile_switcher.py --monitor

pause