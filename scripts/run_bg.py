#!/usr/bin/env python3
"""Truly detached background fill launcher."""
import subprocess, sys, os

fill = r"D:\openclaw_workspace\scripts\fill_incomplete_profiles.py"
py = sys.executable

# 创建一个新会话 + 无窗口 = 完全脱离
proc = subprocess.Popen(
    [py, fill],
    creationflags=0x00000010,  # CREATE_NEW_SESSION
    stdin=subprocess.DEVNULL,
    stdout=subprocess.PIPE,
    stderr=subprocess.PIPE,
)
print(f"Detached process launched. PID: {proc.pid}")
print(f"Check manifest for progress.")
