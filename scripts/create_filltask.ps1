$py = "C:\Users\bangsun\AppData\Local\Programs\Python\Python312\python.exe"
$script = "D:\openclaw_workspace\scripts\fill_incomplete_profiles.py"

# 用 Start-Process 方式运行，不受当前会话影响
$action = New-ScheduledTaskAction -Execute "powershell.exe" -Argument "-NoProfile -WindowStyle Hidden -Command `"& '$py' '$script'`""
$trigger = New-ScheduledTaskTrigger -Once -At (Get-Date).AddMinutes(1)
$settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable -WakeToRun
Register-ScheduledTask -TaskName "OpenClaw_FillPhase0" -Action $action -Trigger $trigger -Settings $settings -Force
Write-Host "Scheduled task created. Will run in 1 minute."
