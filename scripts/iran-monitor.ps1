# Iran War Monitor - Polymarket via Tavily
$date = Get-Date -Format "yyyy-MM-dd HH:mm"

# Run Tavily search - current Iran predictions (note: Khamenei killed Feb 28, 2026)
$searchResult = & node "D:\openclaw_workspace\skills\tavily-search\scripts\search.mjs" "Iran prediction market post Khamenei death 2026" "-n", "5" 2>&1 | Out-String

# Save to temp file for agent to read
$searchResult | Out-File -FilePath "D:\openclaw_workspace\logs\iran-monitor-last.txt" -Encoding UTF8

Write-Host "Data fetched at $date"
