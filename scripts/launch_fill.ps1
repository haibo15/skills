$py = "C:\Users\bangsun\AppData\Local\Programs\Python\Python312\python.exe"
$script = "D:\openclaw_workspace\scripts\fill_incomplete_profiles.py"
$proc = Start-Process -FilePath $py -ArgumentList $script -WorkingDirectory "D:\openclaw_workspace" -WindowStyle Hidden -PassThru
Write-Host "PID: $($proc.Id)"
Start-Sleep 3
if (!$proc.HasExited) {
    Write-Host "Still running: $($proc.Id)"
} else {
    Write-Host "Exited with code: $($proc.ExitCode)"
}
