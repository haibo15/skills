$files = Get-ChildItem "D:\openclaw_workspace\skills\multi-agent-research\reports\batch_manifest*.json"
foreach ($f in $files) {
    $content = Get-Content $f.FullName -Raw -Encoding UTF8
    $data = $content | ConvertFrom-Json
    $keys = @($data.stocks.PSObject.Properties.Name)
    $c = ($keys | Where-Object { $data.stocks.$_.status -eq 'completed' }).Count
    $fa = ($keys | Where-Object { $data.stocks.$_.status -eq 'failed' }).Count
    if ($keys.Count -eq 602) { 
        Write-Host "DONE=$c FAIL=$fa/602" 
    }
}
