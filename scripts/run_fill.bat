@echo off
:: 启动前设置环境变量，压制 httpx/urllib3 日志
set PYTHONUNBUFFERED=1
python.exe "%~dp0fill_incomplete_profiles.py" %*
