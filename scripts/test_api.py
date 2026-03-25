#!/usr/bin/env python3
"""Test MiniMax Chat API connectivity."""
import urllib.request, urllib.error, json, os, sys

api_key = os.environ.get("MINIMAX_API_KEY", "")
print(f"API key present: {bool(api_key)}")
if not api_key:
    print("ERROR: MINIMAX_API_KEY not set!")
    sys.exit(1)

url = "https://api.minimaxi.com/v1/text/chatcompletion_v2"
headers = {
    "Content-Type": "application/json",
    "Authorization": f"Bearer {api_key}",
}
payload = json.dumps({
    "model": "MiniMax-Text-01",
    "messages": [{"role": "user", "content": "Hello, just a test."}],
    "temperature": 0.3,
}).encode("utf-8")

req = urllib.request.Request(url, data=payload, headers=headers, method="POST")
try:
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = json.loads(resp.read().decode("utf-8"))
        print(f"Success! Response: {str(data)[:200]}")
except urllib.error.HTTPError as e:
    body = e.read().decode("utf-8", errors="replace")
    print(f"HTTP Error {e.code}: {body[:300]}")
except Exception as e:
    print(f"Error: {type(e).__name__}: {e}")
