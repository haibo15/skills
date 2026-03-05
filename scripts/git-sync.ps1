# Git Auto Sync Script
$workspace = "D:\openclaw_workspace"
$date = Get-Date -Format "yyyy-MM-dd HH:mm:ss"

Set-Location $workspace

# Check if there are changes to commit
$status = git status --porcelain
$commitCount = ($status | Measure-Object -Line).Lines

if ($status) {
    # Add all changes
    git add -A
    
    # Commit with timestamp
    $commitMsg = "Auto sync: $date"
    git commit -m $commitMsg
    
    # Push to remote (use master branch)
    git push origin master 2>$null
    $pushExitCode = $LASTEXITCODE
    
    if ($pushExitCode -eq 0) {
        Write-Host "Synced at $date - $commitCount files"
        
        # Send notification to Feishu
        $feishuMsg = "Git auto sync completed: $date, committed $commitCount files"
        openclaw message send --message $feishuMsg --target ou_536316328b000126323df9245999a0bd
    }
    else {
        Write-Host "Push failed with exit code: $pushExitCode"
    }
}
else {
    Write-Host "No changes to sync at $date"
}
