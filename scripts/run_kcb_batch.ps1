$env:SKIP_NEWS_SEARCH = "1"
$env:PYTHONIOENCODING = "utf-8"
$logFile = "D:\openclaw_workspace\logs\kcb_batch_20260329_2259.log"
$errLog = "D:\openclaw_workspace\logs\kcb_batch_20260329_2259.err"

Write-Host "[$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')] Starting KCB batch with SKIP_NEWS_SEARCH=1"
Write-Host "PYTHONPATH: $env:PYTHONPATH"
Write-Host "SKIP_NEWS_SEARCH: $env:SKIP_NEWS_SEARCH"

$proc = Start-Process -FilePath "C:\Users\bangsun\AppData\Local\Programs\Python\Python311\python.exe" `
    -ArgumentList "batch_runner.py", "--market", "科创板" `
    -WorkingDirectory "D:\openclaw_workspace\skills\multi-agent-research" `
    -PassThru `
    -RedirectStandardOutput $logFile `
    -RedirectStandardError $errLog `
    -NoNewWindow

Write-Host "[$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')] Process started with PID: $($proc.Id)"
Write-Host "Log file: $logFile"

# Wait a few seconds and check the log
Start-Sleep 5
if (Test-Path $logFile) {
    $content = Get-Content $logFile -Tail 10 -Encoding UTF8
    Write-Host "=== Log tail ==="
    $content | ForEach-Object { Write-Host $_ }
}
