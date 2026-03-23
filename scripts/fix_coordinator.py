"""
修复 coordinator.py：删除峰值拦截逻辑
"""

filepath = r'D:\openclaw_workspace\skills\multi-agent-research\coordinator\coordinator.py'

with open(filepath, 'r', encoding='utf-8') as f:
    content = f.read()

# 1. 删除 docstring 中的峰值拦截描述
old_docstring = """功能：
1. 解析用户输入（股票代码、公司名称）
2. 任务开始前：若工作日北京时间 15:00–17:30，中止并令返回结果含 ``user_message``（飞书/网页等无桌面弹窗，由宿主把该字段当回复展示）；可用 SKIP_MINIMAX_PEAK_GATE=1 跳过
3. Phase 1：基本面优先；默认可并行「技术+情绪」，新闻单独串行（避免与情绪同时打 Tavily）
4. Phase 2：默认可并行「多头+空头」；风控与组合经理始终串行
5. 并发：FORCE_SERIAL=true 时 max_concurrency=1，否则为 2（不再按时段降并发）
6. 生成完整研报，保存到 reports/ 目录（Phase 3）"""

new_docstring = """功能：
1. 解析用户输入（股票代码、公司名称）
2. Phase 1：基本面优先；默认可并行「技术+情绪」，新闻单独串行（避免与情绪同时打 Tavily）
3. Phase 2：默认可并行「多头+空头」；风控与组合经理始终串行
4. 并发：FORCE_SERIAL=true 时 max_concurrency=1，否则为 2
5. 生成完整研报，保存到 reports/ 目录（Phase 3）

【注意】高峰期拦截由主会话执行，coordinator.py 不做峰值拦截。"""

content = content.replace(old_docstring, new_docstring)

# 2. 删除 _peak_gate_bypassed 函数
old_peak_gate = '''def _peak_gate_bypassed() -> bool:
    return _env_truthy("SKIP_MINIMAX_PEAK_GATE") or _env_truthy("ALLOW_PEAK_RESEARCH")


# 飞书 / 网页 / OpenClaw 等无本地弹窗：宿主应展示 analyze_stock 返回的 user_message
MINIMAX_PEAK_WINDOW_USER_MESSAGE = (
    "当前为工作日北京时间 15:00–17:30，MiniMax 此时间段仅允许单路并发，无法运行多智能体投研。\n"
    "请 17:30（北京时间）以后再发起。"
)'''

new_peak_gate = '''# 高峰期判断函数（供主会话调用，coordinator 本身不做峰值拦截）
# is_beijing_weekday_peak_hours() 已定义在上方，供外部使用'''

content = content.replace(old_peak_gate, new_peak_gate)

# 3. 删除 analyze_stock 中的峰值拦截逻辑
old_analyze_peak = '''    stock_code, stock_name = parse_stock_input(stock_input)

    if not _peak_gate_bypassed() and is_beijing_weekday_peak_hours():
        _logger.warning(
            "[ABORT] 工作日北京时间 15:00–17:30 内不执行多智能体研报，请 17:30 后再试"
        )
        return {
            "stock_code": stock_code,
            "stock_name": stock_name,
            "phase0": {},
            "phase1": {},
            "bull": {},
            "bear": {},
            "risk": {},
            "port": {},
            "report_path": "",
            "aborted": True,
            "abort_reason": "minimax_peak_window",
            "user_message": MINIMAX_PEAK_WINDOW_USER_MESSAGE,
        }

    max_concurrency'''

new_analyze_peak = '''    stock_code, stock_name = parse_stock_input(stock_input)

    max_concurrency'''

content = content.replace(old_analyze_peak, new_analyze_peak)

# 4. 删除 main() 中的 user_message 处理
old_main = '''        if result and result.get("aborted"):
            if result.get("abort_reason") == "minimax_peak_window" and result.get("user_message"):
                print(result["user_message"])
            _logger.error(
                f"[DONE] 已终止: {result.get('abort_reason')} | {result['stock_name']}({result['stock_code']})"
            )'''

new_main = '''        if result and result.get("aborted"):
            _logger.error(
                f"[DONE] 已终止: {result.get('abort_reason')} | {result['stock_name']}({result['stock_code']})"
            )'''

content = content.replace(old_main, new_main)

# 5. 删除 CLI 帮助文本中的 SKIP_MINIMAX_PEAK_GATE
old_cli_help = '''    print(
        "╔══════════════════════════════════════════════════════════╗\\n"
        "║     Multi-Agent Research Framework - Coordinator        ║\\n"
        "╠══════════════════════════════════════════════════════════╣\\n"
        "║  Usage: python coordinator.py <stock>                   ║\\n"
        "║                                                          ║\\n"
        "║  Examples:                                              ║\\n"
        "║    python coordinator.py 002602                          ║\\n"
        "║    python coordinator.py  世纪华通(002602)                 ║\\n"
        "╚══════════════════════════════════════════════════════════╝"
    )'''

new_cli_help = '''    print(
        "╔══════════════════════════════════════════════════════════╗\\n"
        "║     Multi-Agent Research Framework - Coordinator        ║\\n"
        "╠══════════════════════════════════════════════════════════╣\\n"
        "║  Usage: python coordinator.py <stock>                   ║\\n"
        "║                                                          ║\\n"
        "║  Examples:                                              ║\\n"
        "║    python coordinator.py 002602                          ║\\n"
        "║    python coordinator.py  世纪华通(002602)                 ║\\n"
        "╚══════════════════════════════════════════════════════════╝"
    )'''

content = content.replace(old_cli_help, new_cli_help)

# 6. 删除 CLI 参数说明中的 SKIP_MINIMAX_PEAK_GATE
old_cli_args = '''    for a in argv:
        if a in ("--refresh-profile", "--refresh-bp"):
            refresh_bp = True
        elif a in ("--skip-peak-gate", "--allow-peak"):
            os.environ["SKIP_MINIMAX_PEAK_GATE"] = "1"'''

new_cli_args = '''    for a in argv:
        if a in ("--refresh-profile", "--refresh-bp"):
            refresh_bp = True'''

content = content.replace(old_cli_args, new_cli_args)

# Remove SKIP_MINIMAX_PEAK_GATE from the env section
old_env_note = '''    \u2554\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550
    \u2550  python coordinator.py --refresh-profile 002602        \u2550
    \u2550  或环境变量：BUSINESS_PROFILE_FORCE_REFRESH=1           \u2550
    \u2550  SKIP_MINIMAX_PEAK_GATE=1  强制跳过高峰期拦截（仅供调试）\u2550'''

new_env_note = ''

with open(filepath, 'w', encoding='utf-8') as f:
    f.write(content)

print("Done!")
print("Changes made:")
print("1. Removed peak gate from analyze_stock()")
print("2. Removed _peak_gate_bypassed() and MINIMAX_PEAK_WINDOW_USER_MESSAGE")
print("3. Removed user_message handling in main()")
print("4. Updated docstring")
print("5. Removed SKIP_MINIMAX_PEAK_GATE from CLI args")
