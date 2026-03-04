#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Send status messages to Feishu for long-running tasks.

Usage:
    python send_status_feishu.py "<message>" "<status_type>" "<step_name>"

Status Types:
    progress - Ongoing work (shows 🔄)
    success  - Task complete (shows ✅)
    error    - Failed task (shows ❌)
    warning  - Issue but continuing (shows ⚠️)

Example:
    python send_status_feishu.py "正在获取数据..." "progress" "fetch"
    python send_status_feishu.py "完成!" "success" "final"
    python send_status_feishu.py "错误: 超时" "error" "api"

Note: This script formats the message. Use OpenClaw message tool to send.
"""

import sys
import os
import json
import subprocess

# Fix UTF-8 output
if sys.platform == "win32":
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

# Status type to emoji mapping
STATUS_EMOJIS = {
    "progress": "🔄",
    "success": "✅",
    "error": "❌",
    "warning": "⚠️"
}

def format_status(message: str, status_type: str, step_name: str) -> str:
    """Format status message."""
    if status_type not in STATUS_EMOJIS:
        raise ValueError(f"Invalid status_type: {status_type}. Must be one of: {list(STATUS_EMOJIS.keys())}")
    
    emoji = STATUS_EMOJIS[status_type]
    formatted = f"{emoji} [{step_name}] {message}"
    
    # Keep it concise (under 200 chars for Feishu)
    if len(formatted) > 200:
        formatted = formatted[:197] + "..."
    
    return formatted

def send_via_openclaw(message: str) -> bool:
    """Send message via OpenClaw CLI."""
    try:
        # Try openclaw first, then clawdbot
        for cmd in ["openclaw", "clawdbot"]:
            result = subprocess.run(
                [cmd, "message", "send", "--message", message],
                capture_output=True,
                text=True,
                timeout=30,
                shell=True
            )
            if result.returncode == 0:
                return True
    except Exception as e:
        print(f"CLI failed: {e}", file=sys.stderr)
    return False

def main():
    if len(sys.argv) < 4:
        print(__doc__)
        # Demo output
        print("\nDemo:")
        print(format_status("正在获取数据...", "progress", "fetch"))
        print(format_status("完成!", "success", "final"))
        print(format_status("错误: 超时", "error", "api"))
        sys.exit(0)
    
    message = sys.argv[1]
    status_type = sys.argv[2]
    step_name = sys.argv[3]
    
    formatted = format_status(message, status_type, step_name)
    
    # Print to stdout (can be captured)
    print(formatted)
    
       
    # Also try to send via OpenClaw (optional)
    auto_send = os.environ.get("TASK_STATUS_AUTO_SEND", "false").lower() == "true"
    if auto_send:
        if send_via_openclaw(formatted):
            print("Sent via OpenClaw", file=sys.stderr)
        else:
            print("Failed to send via OpenClaw", file=sys.stderr)

if __name__ == "__main__":
    main()
