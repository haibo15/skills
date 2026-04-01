"""
在 reports/ 目录启动静态 HTTP 服务。

对 .md 请求：在服务端用 Python-Markdown 转为 HTML，并套用 GitHub 风格样式（CDN），
浏览器中打开为排版后的页面，且不触发「下载」。

依赖: pip install -r scripts/requirements-serve.txt   （或 pip install Markdown）

样式: 使用仓库内 ``reports/assets/github-markdown.min.css``（由脚本以 ``/assets/...`` 引用），**无需联网**即可有 GitHub 风格排版。

用法（在技能根目录 multi-agent-research 下）:
  py scripts/serve_reports.py
  py scripts/serve_reports.py --port 8765
  py scripts/serve_reports.py --plain   # 无 Markdown 库时仅显示源码（<pre>）

浏览器打开: http://127.0.0.1:8765/index.html
"""

from __future__ import annotations

import argparse
import functools
import html
import http.server
from http import HTTPStatus
from pathlib import Path
from urllib.parse import unquote, urlparse

_SKILL_ROOT = Path(__file__).resolve().parents[1]
REPORTS_DIR = _SKILL_ROOT / "reports"
DEFAULT_PORT = 8765

# 与 reports/assets/github-markdown.min.css 同源，离线可用（相对当前站点根目录 / = reports/）
_GITHUB_MD_CSS_PATH = "/assets/github-markdown.min.css"


def _try_markdown_convert(text: str) -> str | None:
    try:
        import markdown
    except ImportError:
        return None
    return markdown.markdown(
        text,
        extensions=[
            "markdown.extensions.extra",
            "markdown.extensions.nl2br",
            "markdown.extensions.sane_lists",
        ],
        output_format="html5",
    )


def _md_to_fallback_pre_page(text: str, title: str) -> str:
    return (
        "<!DOCTYPE html><html lang=\"zh-CN\"><head><meta charset=\"utf-8\">"
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        f"<title>{html.escape(title)}</title>"
        "<style>body{font-family:system-ui,sans-serif;margin:1rem;}"
        "pre{white-space:pre-wrap;word-break:break-word;font-family:Consolas,monospace;}</style>"
        "</head><body>"
        "<p><strong>未安装 Markdown 库</strong>，仅显示源码。请执行: "
        "<code>pip install Markdown</code></p>"
        f"<pre>{html.escape(text)}</pre></body></html>"
    )


def _md_to_rendered_page(text: str, title: str, *, plain: bool) -> str:
    if plain:
        return _md_to_fallback_pre_page(text, title)
    fragment = _try_markdown_convert(text)
    if fragment is None:
        return _md_to_fallback_pre_page(text, title)

    esc_title = html.escape(title)
    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc_title}</title>
<link rel="stylesheet" href="{_GITHUB_MD_CSS_PATH}">
<style>
  body {{ margin: 0; background: #fff; }}
  .markdown-body {{
    box-sizing: border-box;
    min-width: 200px;
    max-width: 980px;
    margin: 0 auto;
    padding: 45px;
  }}
  @media (max-width: 767px) {{
    .markdown-body {{ padding: 16px; }}
  }}
</style>
</head>
<body>
<article class="markdown-body">
{fragment}
</article>
</body>
</html>
"""


class ReportsHandler(http.server.SimpleHTTPRequestHandler):
    """普通文件走父类；.md 转为渲染后的 HTML。"""

    plain_mode: bool = False

    def log_message(self, format: str, *args) -> None:
        if args and len(args) >= 1 and str(args[0]).startswith("GET /favicon"):
            return
        super().log_message(format, *args)

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        rel = unquote(parsed.path).lstrip("/").replace("\\", "/")
        if not rel.lower().endswith(".md"):
            super().do_GET()
            return

        base = Path(self.directory).resolve()
        try:
            full = (base / rel).resolve()
            full.relative_to(base)
        except (ValueError, OSError):
            self.send_error(HTTPStatus.NOT_FOUND)
            return

        if not full.is_file():
            self.send_error(HTTPStatus.NOT_FOUND)
            return

        try:
            text = full.read_text(encoding="utf-8", errors="replace")
        except OSError:
            self.send_error(HTTPStatus.NOT_FOUND)
            return

        page = _md_to_rendered_page(text, full.name, plain=ReportsHandler.plain_mode)
        body = page.encode("utf-8")
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        self.wfile.write(body)


def main() -> None:
    ap = argparse.ArgumentParser(description="Serve reports/; .md rendered to GitHub-style HTML.")
    ap.add_argument(
        "--port",
        type=int,
        default=DEFAULT_PORT,
        help=f"Listen port (default {DEFAULT_PORT})",
    )
    ap.add_argument(
        "--dir",
        type=Path,
        default=REPORTS_DIR,
        help="Directory to serve (default: skill reports/)",
    )
    ap.add_argument(
        "--plain",
        action="store_true",
        help="Do not use Markdown library; show raw source in <pre>",
    )
    args = ap.parse_args()
    root = args.dir.resolve()
    if not root.is_dir():
        raise SystemExit(f"Not a directory: {root}")

    ReportsHandler.plain_mode = args.plain
    handler = functools.partial(ReportsHandler, directory=str(root))

    http.server.ThreadingHTTPServer.allow_reuse_address = True
    with http.server.ThreadingHTTPServer(("", args.port), handler) as httpd:
        print(f"Serving: {root}")
        print(f"  Index: http://127.0.0.1:{args.port}/index.html")
        if args.plain:
            print("  Mode: --plain (no Markdown rendering)")
        else:
            try:
                import markdown  # noqa: F401
            except ImportError:
                print("  [提示] 未安装 Markdown，将回退为源码预览。请: pip install Markdown")
        print("Ctrl+C to stop. (若无效可关闭此窗口结束进程。)")
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\nStopped.")


if __name__ == "__main__":
    main()
