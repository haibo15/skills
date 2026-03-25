$py = "C:\Users\bangsun\AppData\Local\Programs\Python\Python312\python.exe"
$script = "D:\openclaw_workspace\scripts\batch_notify.py"
$cmd = "& '$py' '$script'"

$action = New-ScheduledTaskAction -Execute "powershell.exe" -Argument "-NoProfile -Command $cmd" -WorkingDirectory "D:\openclaw_workspace"
$trigger = New-ScheduledTaskTrigger -Once -At "09:00" -RepetitionInterval (New-TimeSpan -Minutes 2) -RepetitionDuration (New-TimeSpan -Days 1)
$settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable
Register-ScheduledTask -TaskName "OpenClaw_BatchNotify" -Action $action -Trigger $trigger -Settings $settings -Force
Write-Host "Done"
