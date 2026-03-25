import subprocess, json, sys

mcporter = r"C:\Users\bangsun\AppData\Roaming\npm\mcporter.cmd"

print("Test 1: Simple search...")
r = subprocess.run(
    [mcporter, "call", "minimax.web_search", "--query", "TCL科技 2025年 业绩"],
    capture_output=True, text=True, timeout=20, encoding="utf-8", errors="replace"
)
print(f"  rc: {r.returncode}")
if r.stdout:
    try:
        data = json.loads(r.stdout)
        results = data.get("organic", [])
        print(f"  results: {len(results)}")
    except:
        print(f"  stdout: {r.stdout[:200]}")
else:
    print(f"  stdout: (empty)")
print(f"  stderr: {r.stderr[:200] if r.stderr else '(empty)'}")
