@echo off
rem AutoTester, off screen, started minimised: nothing comes to the front, your screen, mouse and keyboard stay yours.
rem The result is in results\report_offscreen.md (and results\last_run.txt); the marks go into docs\TESTING.md.
cd /d "%~dp0"
if not exist results mkdir results
start "GSM AutoTester" /min cmd /c "python -B offscreen_tester.py > results\last_run.txt 2>&1"
