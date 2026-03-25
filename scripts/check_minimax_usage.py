"""Check MiniMax API quota and search usage"""
import os, json, urllib.request, urllib.error

MINIMAX_API_KEY = os.environ.get("MINIMAX_API_KEY", "")
print(f"API Key present: {bool(MINIMAX_API_KEY)}")

# Try to check quota via MiniMax API
# MiniMax account API endpoint
url = "https://api.minimaxi.com/v1/query/quota"
headers = {
    "Authorization": f"Bearer {MINIMAX_API_KEY}",
}
req = urllib.request.Request(url, headers=headers, method="GET")
try:
    with urllib.request.urlopen(req, timeout=10) as resp:
        data = json.loads(resp.read().decode("utf-8"))
        print(f"Quota response: {json.dumps(data, indent=2, ensure_ascii=False)}")
except urllib.error.HTTPError as e:
    body = e.read().decode("utf-8", errors="replace")
    print(f"HTTP {e.code}: {body[:300]}")
except Exception as e:
    print(f"Error: {e}")

# Also try the web_search directly again to see the error
print("\n--- Testing web_search ---")
url2 = "https://api.minimaxi.com/v1/text/chatcompletion_v2"
# Actually let's try MiniMax's usage API
url3 = "https://api.minimaxi.com/v1/query/resource_package"
req3 = urllib.request.Request(url3, headers=headers, method="GET")
try:
    with urllib.request.urlopen(req3, timeout=10) as resp:
        data = json.loads(resp.read().decode("utf-8"))
        print(f"Resource package: {json.dumps(data, indent=2, ensure_ascii=False)}")
except urllib.error.HTTPError as e:
    body = e.read().decode("utf-8", errors="replace")
    print(f"HTTP {e.code}: {body[:300]}")
except Exception as e:
    print(f"Error: {e}")
