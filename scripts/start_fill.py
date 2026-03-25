#!/usr/bin/env python3
"""Launch fill_incomplete_profiles.py without any shell window."""
import os, sys, subprocess

fill = os.path.join(os.path.dirname(__file__), "fill_incomplete_profiles.py")
py = sys.executable

# CREATE_NO_WINDOW = 0x08000000, DETACHED_PROCESS = 0x00000008
DETACHED = 0x00000008
NO_WINDOW = 0x08000000

print(f"Launching: {py} {fill}")
proc = subprocess.Popen(
    [py, fill],
    creationflags=DETACHED | NO_WINDOW,
    stdout=subprocess.DEVNULL,
    stderr=subprocess.DEVNULL,
)
print(f"PID: {proc.pid}")
