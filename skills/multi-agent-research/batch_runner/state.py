"""批处理进程内可中断标志。"""

_g_stop_requested = False


def request_stop() -> None:
    global _g_stop_requested
    _g_stop_requested = True


def is_stop_requested() -> bool:
    return _g_stop_requested


def reset_stop() -> None:
    global _g_stop_requested
    _g_stop_requested = False
