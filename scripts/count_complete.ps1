$log = Get-Content 'C:\Users\bangsun\AppData\Local\Temp\phase0_fill.log' -Encoding UTF8
$complete_true = $log | Where-Object { $_ -match 'complete=True' }
$complete_false = $log | Where-Object { $_ -match 'complete=False' }
Write-Host "Total complete=True: $($complete_true.Count)"
Write-Host "Total complete=False: $($complete_false.Count)"
Write-Host ""
Write-Host "Last 5 complete=True entries:"
$complete_true | Select-Object -Last 5 | ForEach-Object { Write-Host $_ }
Write-Host ""
Write-Host "Last 5 complete=False entries:"
$complete_false | Select-Object -Last 5 | ForEach-Object { Write-Host $_ }
