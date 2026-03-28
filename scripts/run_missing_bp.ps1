[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$python = "C:\Users\bangsun\AppData\Local\Programs\Python\Python311\python.exe"
$script = "D:\openclaw_workspace\scripts\batch_missing_bp.py"
& $python $script --limit 1
