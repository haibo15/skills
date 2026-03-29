import subprocess, sys, os, time

env = os.environ.copy()
env['SKIP_NEWS_SEARCH'] = '1'
env['PYTHONIOENCODING'] = 'utf-8'

os.chdir(r'D:\openclaw_workspace\skills\multi-agent-research')

log_file = open(r'D:\openclaw_workspace\logs\kcb_batch_20260329_2237.log', 'w', encoding='utf-8', buffering=1)

proc = subprocess.Popen(
    [sys.executable, 'batch_runner.py', '--market', '科创板'],
    env=env,
    stdout=log_file,
    stderr=subprocess.STDOUT,
    text=True
)

print(f"Started PID: {proc.pid}")
print(f"Log: kcb_batch_20260329_2237.log")
print(f"Time: {time.strftime('%Y-%m-%d %H:%M:%S')}")

# Wait 20s and check first output
time.sleep(20)

if proc.poll() is None:
    print("Process is running OK!")
    log_file.flush()
    with open(r'D:\openclaw_workspace\logs\kcb_batch_20260329_2237.log', encoding='utf-8') as lf:
        content = lf.read()
    print(f"First {min(500, len(content))} chars of log:")
    print(content[:500])
else:
    print(f"Process exited immediately! Code: {proc.returncode}")
    log_file.close()
    with open(r'D:\openclaw_workspace\logs\kcb_batch_20260329_2237.log', encoding='utf-8') as lf:
        print(lf.read())
