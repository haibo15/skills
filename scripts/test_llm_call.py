"""测试 MiniMax Chat API"""
import os, sys, json, urllib.request, urllib.error

MINIMAX_API_KEY = os.environ.get("MINIMAX_API_KEY", "")
if not MINIMAX_API_KEY:
    print("MINIMAX_API_KEY not set!")
    sys.exit(1)

url = "https://api.minimaxi.com/v1/text/chatcompletion_v2"
headers = {
    "Content-Type": "application/json",
    "Authorization": f"Bearer {MINIMAX_API_KEY}",
}
payload = json.dumps({
    "model": "MiniMax-Text-01",
    "messages": [
        {"role": "user", "content": "用三句话介绍你自己。"}
    ],
    "temperature": 0.3,
}).encode("utf-8")

req = urllib.request.Request(url, data=payload, headers=headers, method="POST")
try:
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = json.loads(resp.read().decode("utf-8"))
        choices = data.get("choices", [])
        if choices:
            content = choices[0].get("message", {}).get("content", "")
            print(f"OK: {content[:200]}")
        else:
            print(f"No choices: {data}")
except Exception as e:
    print(f"Error: {e}")
