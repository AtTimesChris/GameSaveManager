@echo off
cd /d "%~dp0"
if defined SteamTenfoot goto big
if defined SteamGamepadUI goto big
if defined SteamGameId goto steam
python savemanager.py
pause
goto :eof

:big
rem Steam Big Picture: the classic console window, because Steam does not know a Windows Terminal window as ours
start "Game Save Manager" /max /wait conhost.exe python savemanager.py
goto :eof

:steam
start "Game Save Manager" /wait conhost.exe python savemanager.py
