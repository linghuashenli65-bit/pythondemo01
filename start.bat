@echo off
cd /d "%~dp0"
set PYTHONIOENCODING=utf-8
echo FileBrain starting...
echo.
"C:\ProgramData\anaconda3\python.exe" run.py
echo.
echo Server stopped.
pause
