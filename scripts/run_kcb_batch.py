import subprocess
import sys
import os

env = os.environ.copy()
env['SKIP_NEWS_SEARCH'] = '1'
env['PYTHONIOENCODING'] = 'utf-8'

os.chdir(r'D:\openclaw_workspace\skills\multi-agent-research')

proc = subprocess.Popen(
    [sys.executable, 'batch_runner.py', '--market', '科创板'],
    env=env,
    stdout=subprocess.PIPE,
    stderr=subprocess.STDOUT,
    text=True, encoding='utf-8', errors='replace'
)

print(f"PID: {proc.pid}")
print("Process started, logging output...")

# Read first few lines
for i, line in enumerate(proc.stdout):
    print(line.rstrip())
    if i > 20:
        break

print("--- First 21 lines above ---")
print(f"Process is still running: {proc.poll() is None}")
