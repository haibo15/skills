import subprocess
import sys
import os

env = os.environ.copy()
env['SKIP_NEWS_SEARCH'] = '1'
env['PYTHONIOENCODING'] = 'utf-8'

os.chdir(r'D:\openclaw_workspace\skills\multi-agent-research')

log_file = open(r'D:\openclaw_workspace\logs\kcb_batch_20260329_2259.log', 'w', encoding='utf-8', buffering=1)

proc = subprocess.Popen(
    [sys.executable, 'batch_runner.py', '--market', '科创板'],
    env=env,
    stdout=log_file,
    stderr=subprocess.STDOUT,
    text=True
)

print(f"Started PID: {proc.pid}, log: kcb_batch_20260329_2259.log")
print(f"Process poll: {proc.poll()}")

# Wait 10 seconds to see if it starts
import time
time.sleep(10)

if proc.poll() is None:
    print("Process is running!")
    # Check log
    log_file.flush()
    with open(r'D:\openclaw_workspace\logs\kcb_batch_20260329_2259.log', encoding='utf-8') as lf:
        content = lf.read()
    print(f"Log content ({len(content)} chars):")
    print(content[:1000])
else:
    print(f"Process exited with code: {proc.returncode}")
    log_file.close()
    with open(r'D:\openclaw_workspace\logs\kcb_batch_20260329_2259.log', encoding='utf-8') as lf:
        content = lf.read()
    print(f"Log: {content}")
