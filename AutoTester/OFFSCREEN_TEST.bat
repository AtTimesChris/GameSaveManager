@echo off
rem AutoTester, off screen: tests without using your screen, mouse or keyboard.
cd /d "%~dp0"
set "PY=python"
if exist "..\.venv\Scripts\python.exe" set "PY=..\.venv\Scripts\python.exe"
"%PY%" offscreen_tester.py %*
pause
