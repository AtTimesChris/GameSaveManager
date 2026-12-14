@echo off
rem AutoTester, on screen: uses the real mouse and keyboard. Leave the PC alone; hold Esc to stop.
cd /d "%~dp0"
set "PY=python"
if exist "..\.venv\Scripts\python.exe" set "PY=..\.venv\Scripts\python.exe"
"%PY%" onscreen_tester.py %*
pause
