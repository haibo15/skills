#!/usr/bin/env python3
"""Wrapper that runs fill_incomplete_profiles.py with stderr suppressed"""
import sys, subprocess, os

# 确保 python.exe 可找到
py = sys.executable
script = os.path.join(os.path.dirname(__file__), "fill_incomplete_profiles.py")

# 重定向 stderr 到空设备，避免 PowerShell 误判退出码
result = subprocess.run(
    [py, script],
    stderr=subprocess.DEVNULL,  # 丢弃 httpx DEBUG 日志
    stdout=None,  # 继承父进程 stdout
    text=True,
    encoding="utf-8",
    errors="replace",
)
sys.exit(result.returncode)
