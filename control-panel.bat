@echo off
rem Double-click to open the AI-Tester control panel in your browser.
cd /d "%~dp0"
where py >nul 2>nul
if %errorlevel%==0 (py -3 _tools\control_panel.py) else (python _tools\control_panel.py)
pause
