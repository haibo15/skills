# Git Auto Sync Script
$workspace = "D:\openclaw_workspace"
$date = Get-Date -Format "yyyy-MM-dd HH:mm:ss"

Set-Location $workspace

# Check if there are changes to commit
$status = git status --porcelain

if ($status) {
    # Add all changes
    git add -A
    
    # Commit with timestamp
    $commitMsg = "Auto sync: $date"
    git commit -m $commitMsg
    
    # Push to remote
    $pushResult = git push origin main 2>&1
    
    if ($LASTEXITCODE -eq 0) {
        Write-Host "Synced at $date"
        
        # Send notification to Feishu
        $commitCount = ($status | Measure-Object -Line).Lines
        $feishuMsg = "Git auto sync completed: $date, committed $commitCount files"
        openclaw message send --message $feishuMsg --target ou_536316328b000126323df9245999a0bd
    }
    else {
        Write-Host "Push failed"
    }
}
else {
    Write-Host "No changes to sync at $date"
}
