@echo off
rem OpenClaw Gateway (v2026.2.26)
set "TMPDIR=C:\Users\bangsun\AppData\Local\Temp"
set "PATH=C:\Users\bangsun\.local\bin;c:\Users\bangsun\AppData\Local\Programs\cursor\resources\app\bin;C:\WINDOWS\system32;C:\WINDOWS;C:\WINDOWS\System32\Wbem;C:\WINDOWS\System32\WindowsPowerShell\v1.0\;C:\WINDOWS\System32\OpenSSH\;C:\Program Files\Zero Install;C:\Program Files (x86)\NVIDIA Corporation\PhysX\Common;C:\Program Files\dotnet\;C:\Users\bangsun\AppData\Local\Programs\Python\Python313\Scripts\;C:\Users\bangsun\AppData\Local\Programs\Python\Python313\;C:\Users\bangsun\AppData\Local\Microsoft\WindowsApps;C:\Program Files\nodejs\;C:\Program Files\Git\bin\;C:\Program Files\GitHub CLI\;C:\Program Files\Pandoc\;C:\Users\bangsun\AppData\Local\Programs\Python\Python312\Scripts\;C:\Users\bangsun\AppData\Local\Programs\Python\Python312\;C:\Users\bangsun\AppData\Local\Programs\Python\Launcher\;C:\Users\bangsun\AppData\Roaming\npm;C:\Users\bangsun\AppData\Local\Microsoft\WinGet\Packages\astral-sh.uv_Microsoft.Winget.Source_8wekyb3d8bbwe"
set "OPENCLAW_GATEWAY_PORT=18789"
set "OPENCLAW_GATEWAY_TOKEN=REDACTED"
set "OPENCLAW_SYSTEMD_UNIT=openclaw-gateway.service"
set "OPENCLAW_SERVICE_MARKER=openclaw"
set "OPENCLAW_SERVICE_KIND=gateway"
set "OPENCLAW_SERVICE_VERSION=2026.2.26"
set "TZ=Asia/Shanghai"
"C:\Program Files\nodejs\node.exe" C:\Users\bangsun\AppData\Roaming\npm\node_modules\openclaw\dist\index.js gateway --port 18789
