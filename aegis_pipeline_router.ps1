param([string]$Task = "Create AI video + voiceover + thumbnail pipeline")
Write-Host "`n=== AEGIS-27 LIVE ENGINE ===" -ForegroundColor Cyan
Write-Host "Task: $Task" -ForegroundColor Yellow
if (Get-Command python -ErrorAction SilentlyContinue) {
    python "C:\AEGIS-27\03_Agent_Pipelines\aegis_engine.py" $Task
} else {
    Write-Host "[WARN] Python not found in PATH; logging via PowerShell fallback." -ForegroundColor DarkYellow
    $idx = "C:\AEGIS-27\00_System_Index\pipeline_runs.csv"
    if (-not (Test-Path $idx)) { "timestamp,domain,agents,artifact,task" | Set-Content $idx -Encoding UTF8 }
    "`"$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')`",`"General Router`",`"PowerShell Node`",`"Plan Ready`",`"$Task`"" | Add-Content $idx -Encoding UTF8
}
Write-Host "Logged -> C:\AEGIS-27\00_System_Index\pipeline_runs.csv" -ForegroundColor Green
