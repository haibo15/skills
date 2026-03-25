#!/usr/bin/env python3
"""Launch fill_incomplete_profiles.py as a truly detached background process."""
import subprocess, sys, os, time

fill_script = os.path.join(os.path.dirname(__file__), "fill_incomplete_profiles.py")
py_exe = sys.executable

# Windows: CREATE_NEW_PROCESS_GROUP + DETACHED_PROCESS = 完全脱离当前会话
creationflags = 0x00000008  # CREATE_NEW_PROCESS_GROUP (Windows)

proc = subprocess.Popen(
    [py_exe, fill_script],
    cwd=os.path.dirname(fill_script),
    stdout=subprocess.PIPE,
    stderr=subprocess.PIPE,
    creationflags=creationflags,
)
print(f"Started fill script as detached process. PID: {proc.pid}")
print(f"Script will run in background. Check manifest for progress.")
