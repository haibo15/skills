$content = Get-Content 'D:\openclaw_workspace\skills\multi-agent-research\reports\batch_manifest.json' -Encoding UTF8 -Raw
$trueCount = ([regex]::Matches($content, '"profile_complete":\s*true')).Count
$falseCount = ([regex]::Matches($content, '"profile_complete":\s*false')).Count
$noneCount = ([regex]::Matches($content, '"profile_complete":')).Count - $trueCount - $falseCount
Write-Host "profile_complete=true: $trueCount"
Write-Host "profile_complete=false: $falseCount"
Write-Host "profile_complete not set: $($noneCount)"
Write-Host "Total stocks in manifest: $((Get-Content 'D:\openclaw_workspace\skills\multi-agent-research\reports\batch_manifest.json' -Encoding UTF8 -Raw | ConvertFrom-Json).stocks.Count)"
