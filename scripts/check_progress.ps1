$json = Get-Content 'D:\openclaw_workspace\skills\multi-agent-research\reports\batch_manifest.json' -Encoding UTF8 -Raw | ConvertFrom-Json
$stocks = $json.stocks
$names = $stocks.PSObject.Properties.Name
$completed_true = @()
$completed_false = @()
foreach ($code in $names) {
    $s = $stocks.$code
    if ($s.status -eq 'completed') {
        if ($s.profile_complete -eq $true) { $completed_true += $code }
        elseif ($s.profile_complete -eq $false) { $completed_false += $code }
    }
}
Write-Host "status=completed + profile_complete=true: $($completed_true.Count)"
Write-Host "status=completed + profile_complete=false: $($completed_false.Count)"
Write-Host "Last 3 completed+true stocks:"
$completed_true[-3..-1] | ForEach-Object { Write-Host "  $_ : $($stocks.$_.name)" }
