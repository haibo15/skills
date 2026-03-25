"""测试 Tavily 搜索"""
import json, urllib.request, urllib.error

api_key = __import__("os").environ.get("TAVILY_API_KEY", "")
print(f"Tavily key: {api_key[:10]}..." if api_key else "NOT SET")

if not api_key:
    print("No Tavily key!")
else:
    url = "https://api.tavily.com/search"
    payload = json.dumps({
        "api_key": api_key,
        "query": "TCL科技 2025年 业绩",
        "max_results": 5,
    }).encode("utf-8")
    req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            results = data.get("results", [])
            print(f"Tavily results: {len(results)}")
            for r in results[:3]:
                print(f"  - {r.get('title','')[:60]}")
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace")
        print(f"HTTP {e.code}: {body[:300]}")
    except Exception as e:
        print(f"Error: {e}")
