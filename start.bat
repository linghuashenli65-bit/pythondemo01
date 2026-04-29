@echo off
chcp 65001 >nul
cd /d "%~dp0"

echo.
echo   ╔══════════════════════════════════════╗
echo   ║        FileBrain v1.0                ║
echo   ║      本地文件语义搜索引擎              ║
echo   ╚══════════════════════════════════════╝
echo.
echo   正在启动服务...
echo.

set PYTHONIOENCODING=utf-8
set PYTHONPATH=%CD%

:: 尝试 Anaconda Python
where python >nul 2>&1
if %ERRORLEVEL% EQU 0 (
    python run.py
    if %ERRORLEVEL% EQU 0 goto :end
)

:: 尝试 python3
where python3 >nul 2>&1
if %ERRORLEVEL% EQU 0 (
    python3 run.py
    if %ERRORLEVEL% EQU 0 goto :end
)

:: 尝试 Anaconda 路径
if exist "C:\ProgramData\anaconda3\python.exe" (
    "C:\ProgramData\anaconda3\python.exe" run.py
    if %ERRORLEVEL% EQU 0 goto :end
)

echo.
echo   ! 未找到 Python，请先安装 Python 3.10+
pause
exit /b 1

:end
pause
