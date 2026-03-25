"""MiniMax Chat Completion API 调用"""
import os
import json
import urllib.request
import urllib.error

MINIMAX_API_KEY = os.environ.get("MINIMAX_API_KEY", "")


def call_minimax_chat(
    messages: list,
    model: str = "MiniMax-Text-01",
    temperature: float = 0.3,
    timeout: int = 60,
) -> tuple[str, bool]:
    """
    调用 MiniMax Chat Completion API。

    返回 (content, error_occurred)
    - content: 模型返回的文本内容
    - error_occurred: True 表示调用失败
    """
    if not MINIMAX_API_KEY:
        return "", True

    url = "https://api.minimaxi.com/v1/text/chatcompletion_v2"
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {MINIMAX_API_KEY}",
    }
    payload = json.dumps({
        "model": model,
        "messages": messages,
        "temperature": temperature,
    }).encode("utf-8")

    req = urllib.request.Request(url, data=payload, headers=headers, method="POST")

    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            choices = data.get("choices", [])
            if choices:
                return choices[0].get("message", {}).get("content", ""), False
            return "", True
    except (urllib.error.URLError, urllib.error.HTTPError, json.JSONDecodeError, TimeoutError) as e:
        return "", True


if __name__ == "__main__":
    # 测试
    os.environ["MINIMAX_API_KEY"] = os.environ.get("MINIMAX_API_KEY", "")
    if not os.environ.get("MINIMAX_API_KEY"):
        print("MINIMAX_API_KEY not set")
    else:
        resp, err = call_minimax_chat([
            {"role": "user", "content": "Say hello in one sentence."}
        ])
        print(f"Error: {err}, Response: {resp[:100]}")
