#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
批处理完成通知检查脚本
检查 batch_completion_report.json，发现批处理完成则发飞书通知，然后删除文件。
由 Windows 任务计划程序每 1-2 分钟调用一次。
"""

import os
import sys
import json
import subprocess

# UTF-8 输出（兼容 Windows GBK 控制台）
if sys.platform == "win32":
    import codecs
    sys.stdout = codecs.getwriter("utf-8")(sys.stdout.buffer)

REPORT_PATH = r"D:\openclaw_workspace\output\batch_completion_report.json"

if not os.path.exists(REPORT_PATH):
    sys.exit(0)  # 没有待处理的通知，安静退出

try:
    with open(REPORT_PATH, "r", encoding="utf-8") as f:
        report = json.load(f)
except (json.JSONDecodeError, IOError):
    sys.exit(1)

reason_map = {
    "window_end": "窗口时间到自然结束",
    "all_done": "全部股票分析完成",
    "interrupted": "被中断了",
    "error": "运行异常",
}

reason_cn = reason_map.get(report.get("reason", ""), report.get("reason", ""))
completed = report.get("completed", 0)
failed = report.get("failed", 0)
complete_count = report.get("profile_complete", 0)
incomplete_count = report.get("profile_incomplete", 0)
last_code = report.get("last_completed_code", "—")

# 拼接通知内容（飞书换行符不可靠，用全角逗号分隔）
parts = []
parts.append(f"🐷 批处理 {reason_cn}！")
parts.append(f"✅ 完成: {completed} 只")

if failed > 0:
    parts.append(f"❌ 失败: {failed} 只")

if completed > 0:
    parts.append(f"📋 档案完整: {complete_count} 只")
    if incomplete_count > 0:
        parts.append(f"📋 档案骨架: {incomplete_count} 只")

parts.append(f"🔖 最新: {last_code}")

message = "，".join(parts)

# 发飞书（使用完整路径避免 PATH 问题）
target_user = "ou_536316328b000126323df9245999a0bd"
openclaw_cmd = r"C:\Users\bangsun\AppData\Roaming\npm\openclaw.cmd"
cmd = [openclaw_cmd, "message", "send",
       "--channel", "feishu",
       "--target", target_user,
       "--message", message]

result = subprocess.run(
    cmd,
    capture_output=True,
    text=True,
    encoding="utf-8",
    timeout=30,
)

# 发送成功则删除报告文件
if result.returncode == 0:
    try:
        os.remove(REPORT_PATH)
        print(f"[OK] 通知已发送并删除报告文件")
    except OSError:
        print(f"[WARN] 通知已发送，但删除文件失败: {REPORT_PATH}")
else:
    print(f"[ERROR] 发送失败: {result.returncode}")
    print(f"stdout: {result.stdout}")
    print(f"stderr: {result.stderr}")
    sys.exit(1)

print(f"[DONE] {message}")
