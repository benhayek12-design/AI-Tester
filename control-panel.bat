@echo off
rem Double-click to open the AI-Tester control panel in your browser.
rem Several Pythons can be installed side by side; this uses the first one that has the
rem packages from requirements.txt, so a newer Python without them does not stop the panel.
cd /d "%~dp0"
set "PY="
call :try python
if not defined PY call :try py -3
if not defined PY for /f "tokens=1" %%v in ('py -0p 2^>nul') do if not defined PY call :try py %%v
if not defined PY (
  echo No Python on this computer has AI-Tester's packages installed yet.
  echo Install them once, then double-click this file again:
  echo.
  echo     python -m pip install -r requirements.txt
  echo.
  pause
  exit /b 1
)
%PY% _tools\control_panel.py
pause
exit /b

:try
%* -c "import yaml" >nul 2>nul && set "PY=%*"
exit /b
