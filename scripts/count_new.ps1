$log = Get-Content 'C:\Users\bangsun\AppData\Local\Temp\phase0_fill.log' -Encoding UTF8
$today = Get-Date -Format "HH:mm"
Write-Host "Current time: $today"
Write-Host "Total lines: $($log.Count)"
$complete = @($log | Where-Object { $_ -match 'complete=True' }).Count
$fail = @($log | Where-Object { $_ -match 'FAIL \|' }).Count
Write-Host "Complete: $complete"
Write-Host "Failed: $fail"
Write-Host "Last line: $($log[$log.Count-1])"
