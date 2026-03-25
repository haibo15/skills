import subprocess, json

mcporter = r"C:\Users\bangsun\AppData\Roaming\npm\mcporter.cmd"

print("Test 1: Simple web search...")
r = subprocess.run(
    [mcporter, "call", "minimax.web_search", "--query", "test"],
    capture_output=True, text=True, timeout=20, encoding="utf-8", errors="replace"
)
print(f"  rc: {r.returncode}")
print(f"  stdout: {r.stdout.strip()[:300]}")
print(f"  stderr: {r.stderr.strip()[:200]}")
