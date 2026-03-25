$m = Get-Content 'D:\openclaw_workspace\skills\multi-agent-research\reports\batch_manifest.json' -Encoding UTF8 -Raw | ConvertFrom-Json
$s = $m.stocks
$complete = @($s.Values | Where-Object { $_.profile_complete -eq $true }).Count
$failed = @($s.Values | Where-Object { $_.status -eq 'failed' }).Count
$pending = @($s.Values | Where-Object { $_.status -eq 'pending' }).Count
Write-Host "profile_complete=True: $complete"
Write-Host "failed: $failed"
Write-Host "pending: $pending"
Write-Host "last_updated: $($m.last_updated)"
Write-Host "last_completed: $($m.last_completed_code)"
