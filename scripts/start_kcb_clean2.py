import subprocess
import sys
import os
import time

env = os.environ.copy()
env['SKIP_NEWS_SEARCH'] = '1'
env['PYTHONIOENCODING'] = 'utf-8'

os.chdir(r'D:\openclaw_workspace\skills\multi-agent-research')

# Use ASCII manifest name - "kechuangban" instead of Chinese
# Check what manifest name works
manifest_name = "科创板"  # This must match the key in SPLIT_MANIFESTS

proc = subprocess.Popen(
    [sys.executable, 'batch_runner.py', '--manifest', manifest_name, '--all-incomplete'],
    env=env,
    stdout=subprocess.PIPE,
    stderr=subprocess.STDOUT,
    text=True
)

print(f"Started PID: {proc.pid}")

# Read output for 30 seconds
start = time.time()
output_lines = []
while time.time() - start < 30:
    line = proc.stdout.readline()
    if line:
        output_lines.append(line.rstrip())
        print(line.rstrip())
    if proc.poll() is not None:
        print(f"\nProcess exited with code: {proc.returncode}")
        break

if proc.poll() is None:
    print(f"\nProcess is still running (PID: {proc.pid}) after 30s - good!")
    print("Batch has started successfully.")
