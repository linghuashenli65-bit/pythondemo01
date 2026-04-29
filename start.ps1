$host.UI.RawUI.WindowTitle = "FileBrain"
Write-Host "`n  FileBrain v1.0 - 本地文件语义搜索引擎`n" -ForegroundColor Cyan
Write-Host "  正在启动服务...`n" -ForegroundColor Yellow

$env:PYTHONIOENCODING = "utf-8"
$env:PYTHONPATH = $PSScriptRoot

$python = $null
if (Test-Path "C:\ProgramData\anaconda3\python.exe") {
    $python = "C:\ProgramData\anaconda3\python.exe"
} else {
    $python = (Get-Command python -ErrorAction SilentlyContinue).Source
}

if (-not $python) {
    Write-Host "  ! 未找到 Python，请先安装" -ForegroundColor Red
    Read-Host "`n  按 Enter 退出"
    exit 1
}

Write-Host "  Python: $python`n" -ForegroundColor Gray
& $python "$PSScriptRoot\run.py"

Write-Host "`n  服务已停止。" -ForegroundColor Yellow
Read-Host "  按 Enter 退出"
