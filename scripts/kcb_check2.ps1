# Check progress for 科创板 manifest
$files = Get-ChildItem "D:\openclaw_workspace\skills\multi-agent-research\reports\batch_manifest*.json"
foreach ($f in $files) {
    $content = Get-Content $f.FullName -Raw -Encoding UTF8
    $data = $content | ConvertFrom-Json
    $keys = @($data.stocks.PSObject.Properties.Name)
    $c = ($keys | Where-Object { $data.stocks.$_.status -eq 'completed' }).Count
    $p = ($keys | Where-Object { $data.stocks.$_.status -eq 'pending' }).Count
    $fa = ($keys | Where-Object { $data.stocks.$_.status -eq 'failed' }).Count
    Write-Host "SIZE=$($f.Length) TOTAL=$($keys.Count) DONE=$c FAIL=$fa PEND=$p"
}
