import subprocess
import sys
import os
import time

env = os.environ.copy()
env['SKIP_NEWS_SEARCH'] = '1'
env['PYTHONIOENCODING'] = 'utf-8'

os.chdir(r'D:\openclaw_workspace\skills\multi-agent-research')

proc = subprocess.Popen(
    [sys.executable, 'batch_runner.py', '--manifest', '科创板', '--all-incomplete'],
    env=env,
    stdout=subprocess.PIPE,
    stderr=subprocess.STDOUT,
    encoding='utf-8',
    errors='replace'
)

print(f"Started PID: {proc.pid}")

# Read output for 45 seconds
start = time.time()
output_lines = []
while time.time() - start < 45:
    line = proc.stdout.readline()
    if line:
        output_lines.append(line.rstrip())
        print(line)
    if proc.poll() is not None:
        remaining = proc.stdout.read()
        if remaining:
            print(remaining)
        print(f"\nProcess exited with code: {proc.returncode}")
        break

if proc.poll() is None:
    print(f"\n=== Process still running (PID: {proc.pid}) after 45s - batch started! ===")
    print("It will continue running in background.")
