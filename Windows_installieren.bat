@echo off
rem MSTModloader - Installation fuer Windows (Doppelklick)
rem Vorher die zip-Datei vollstaendig entpacken!
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0installer\install_windows.ps1"
echo.
pause
