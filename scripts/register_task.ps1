$py = "C:\Users\bangsun\AppData\Local\Programs\Python\Python312\python.exe"
$script = "D:\openclaw_workspace\scripts\fill_incomplete_profiles.py"
$action = New-ScheduledTaskAction -Execute $py -Argument "`"$script`"" -WorkingDirectory "D:\openclaw_workspace"
$trigger = New-ScheduledTaskTrigger -Once -At (Get-Date).AddMinutes(1)
$settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable
Register-ScheduledTask -TaskName "OpenClaw_FillPhase0_Run" -Action $action -Trigger $trigger -Settings $settings -Force -Description "Fill Phase0 profiles"
Write-Host "Task registered. Will run in 1 minute."
