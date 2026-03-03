$lines = Get-Content C:\Users\bangsun\.openclaw\gateway.cmd
$newLines = @()
foreach ($line in $lines) {
    $newLines += $line
    if ($line -match 'OPENCLAW_SERVICE_VERSION') {
        $newLines += 'set "TZ=Asia/Shanghai"'
    }
}
Set-Content -Path C:\Users\bangsun\.openclaw\gateway.cmd -Value $newLines
