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

:: 先试 Anaconda Python（最可靠）
if exist "C:\ProgramData\anaconda3\python.exe" (
    echo   [使用 Anaconda Python]
    "C:\ProgramData\anaconda3\python.exe" run.py
    goto :end
)

:: 再试系统 python
where python >nul 2>&1
if %ERRORLEVEL% EQU 0 (
    echo   [使用系统 Python]
    python run.py
    goto :end
)

:: 都没找到
echo.
echo   ! 未找到 Python
echo   请先安装 Python 或检查 https://python.org
pause
exit /b 1

:end
echo.
echo   服务已停止，关闭此窗口退出。
pause
