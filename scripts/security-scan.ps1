# OpenClaw Security Scan Script
$ErrorActionPreference = "Continue"
$timestamp = Get-Date -Format "yyyy-MM-dd HH:mm:ss"

Write-Host "=== OpenClaw Security Scan ==="
Write-Host "Time: $timestamp"

# Ensure SNYK_TOKEN is set
if (-not $env:SNYK_TOKEN) {
    $snykToken = [Environment]::GetEnvironmentVariable("SNYK_TOKEN", "User")
    if ($snykToken) {
        $env:SNYK_TOKEN = $snykToken
        Write-Host "SNYK_TOKEN loaded from environment"
    }
}

# Scan skills directory
$output = & uvx snyk-agent-scan@latest --skills "D:\openclaw_workspace\skills" --json 2>&1
$exitCode = $LASTEXITCODE

# Parse JSON
try {
    $json = $output | ConvertFrom-Json
}
catch {
    Write-Host "Failed to parse JSON"
    exit 1
}

$totalFindings = 0
if ($json.findings) {
    foreach ($finding in $json.findings) {
        $issues = $finding.issues
        if ($issues) {
            $count = ($issues | Measure-Object).Count
            $totalFindings += $count
        }
    }
}

Write-Host "Total issues found: $totalFindings"

# Save result
@{
    timestamp = $timestamp
    totalFindings = $totalFindings
    exitCode = $exitCode
} | ConvertTo-Json | Out-File -FilePath "D:\openclaw_workspace\data\security-scan.json" -Encoding UTF8

exit $exitCode
