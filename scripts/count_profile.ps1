$content = Get-Content 'D:\openclaw_workspace\skills\multi-agent-research\reports\batch_manifest.json' -Encoding UTF8 -Raw
$matches = [regex]::Matches($content, '"profile_complete":\s*(true|false)')
$trueCount = @($matches | Where-Object { $_.Groups[1].Value -eq 'true' }).Count
$falseCount = @($matches | Where-Object { $_.Groups[1].Value -eq 'false' }).Count
Write-Host "profile_complete=True: $trueCount"
Write-Host "profile_complete=False: $falseCount"
$header = $content.Substring(0, 500)
Write-Host "Header snippet:"
Write-Host $header
