# Git Auto Sync Script
$workspace = "D:\openclaw_workspace"
$date = Get-Date -Format "yyyy-MM-dd HH:mm"

Set-Location $workspace

# Check if there are changes to commit
$status = git status --porcelain
if ($status) {
    # Add all changes
    git add -A
    
    # Commit with timestamp
    $message = "Auto sync: $date"
    git commit -m $message
    
    # Push to remote
    git push origin main
    
    Write-Host "Synced at $date"
} else {
    Write-Host "No changes to sync at $date"
}
