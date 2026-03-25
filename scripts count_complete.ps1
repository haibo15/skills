$lines = Get-Content 'C:\Users\bangsun\AppData\Local\Temp\phase0_fill.log' -Encoding UTF8
$complete = ($lines | Where-Object { $_ -match 'complete=True' }).Count
$failed = ($lines | Where-Object { $_ -match 'FAIL \|' }).Count
Write-Host "Complete: $complete"
Write-Host "Failed: $failed"
Write-Host "Last 3 lines:"
$lines | Select-Object -Last 3 | ForEach-Object { Write-Host $_ }
