"""
StockArchive：季度财务与指标存档、历史加载、研报副本、追踪摘要。
"""

import json
import os
from datetime import datetime
from typing import Dict, List, Optional

from report_generator.archive_metrics_compute import (
    CALC_AVAILABLE,
    _convert_cumulative_to_single,
    compute_period_metrics,
)
from report_generator.archive_news import save_news_snapshot as save_news_snapshot_fn
from report_generator.archive_paths import get_stock_folder
from report_generator.archive_periods import latest_period_from_list, period_from_end_date


class StockArchive:
    """股票历史数据存档管理器"""

    def __init__(self, stock_code: str, stock_name: str = ""):
        self.stock_code = stock_code
        self.stock_name = stock_name
        self.folder = get_stock_folder(stock_code, stock_name)
        self.meta_path = os.path.join(self.folder, "meta.json")

    def financials_path(self, period: str) -> str:
        return os.path.join(self.folder, "financials", f"{period}.json")

    def metrics_path(self, period: str) -> str:
        return os.path.join(self.folder, "metrics", f"{period}_metrics.json")

    def reports_path(self, filename: str) -> str:
        return os.path.join(self.folder, "reports", filename)

    def news_dir_path(self) -> str:
        return os.path.join(self.folder, "news")

    def save_news_snapshot(self, snapshot: Dict) -> Optional[str]:
        """写入 news/news_YYYYMMDD_HHMM.json 并 prune（见 archive_news.save_news_snapshot）。"""
        return save_news_snapshot_fn(self.stock_code, self.stock_name, snapshot)

    def load_meta(self) -> Optional[Dict]:
        """加载 meta.json，不存在返回 None"""
        if not os.path.exists(self.meta_path):
            return None
        try:
            with open(self.meta_path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return None

    def save_meta(self, meta: Dict):
        """保存 meta.json"""
        meta["stock_code"] = self.stock_code
        meta["last_updated"] = datetime.now().strftime("%Y-%m-%d")
        with open(self.meta_path, "w", encoding="utf-8") as f:
            json.dump(meta, f, ensure_ascii=False, indent=2)

    def init_meta(self, basic_info: Dict):
        """从 basic_info 初始化 meta.json（首次存档时调用）"""
        existing = self.load_meta()
        if existing:
            self.save_meta(existing)
            return
        meta = {
            "stock_code": self.stock_code,
            "stock_name": self.stock_name or basic_info.get("name", ""),
            "industry": basic_info.get("industry", ""),
            "list_date": basic_info.get("list_date", ""),
            "market": basic_info.get("market", ""),
            "created_at": datetime.now().strftime("%Y-%m-%d"),
            "last_updated": datetime.now().strftime("%Y-%m-%d"),
        }
        self.save_meta(meta)

    def save_quarterly_data(
        self,
        income_data: List[Dict],
        metrics: Dict,
        basic_info: Dict,
        fina_list: List[Dict] = None,
    ):
        """
        保存所有季度财务数据 + 计算指标（遍历所有未存档的季度）

        Args:
            income_data: 利润表原始数据列表
            metrics: calculate_key_metrics() 返回的最新季度指标字典
            basic_info: 股票基本信息字典
            fina_list: 财务指标列表（用于 ROE 等）
        """
        self.init_meta(basic_info)

        if not income_data:
            return

        seen = set()
        deduped = []
        for item in income_data:
            d = str(item.get("end_date", ""))
            if d and d not in seen:
                seen.add(d)
                deduped.append(item)
        deduped.sort(key=lambda x: x.get("end_date", ""), reverse=True)
        if CALC_AVAILABLE and _convert_cumulative_to_single:
            income_single = _convert_cumulative_to_single(deduped)
        else:
            income_single = deduped
        income_single.sort(key=lambda x: x.get("end_date", ""), reverse=True)

        period, _ = latest_period_from_list(income_data)
        if not period:
            return

        saved_any = False
        for target_item in income_single:
            p = period_from_end_date(
                target_item.get("end_date", ""),
                target_item.get("end_type", ""),
            )
            if not p:
                continue

            if os.path.exists(self.metrics_path(p)):
                continue

            if p == period:
                period_metrics = dict(metrics)
                period_metrics["yoy_roe"] = metrics.get("yoy_roe")
                period_metrics["qoq_roe"] = metrics.get("qoq_roe")
                period_metrics["roe_trend"] = metrics.get("roe_trend")
            else:
                period_metrics = (
                    compute_period_metrics(income_single, target_item, metrics)
                    if CALC_AVAILABLE
                    else {}
                )

            tgt_end_type = target_item.get("end_type", "")
            tgt_year = target_item.get("year", 0)
            tgt_single = None
            for sq in income_single:
                if sq.get("end_date") == target_item.get("end_date") and sq.get("end_type") == tgt_end_type:
                    tgt_single = sq
                    break
            if tgt_single is None:
                tgt_single = target_item

            financials_record = {
                "stock_code": self.stock_code,
                "period": p,
                "end_date": target_item.get("end_date", ""),
                "end_type": tgt_end_type,
                "ann_date": target_item.get("ann_date", ""),
                "revenue_cumulative": target_item.get("revenue", None),
                "revenue_single": tgt_single.get("revenue") if tgt_single else None,
                "n_income_cumulative": target_item.get("n_income", None),
                "n_income_single": tgt_single.get("n_income") if tgt_single else None,
                "basic_eps": target_item.get("basic_eps", None),
                "source": "tushare",
                "fetched_at": datetime.now().strftime("%Y-%m-%dT%H:%M:%S+08:00"),
            }
            fin_dir = os.path.join(self.folder, "financials")
            os.makedirs(fin_dir, exist_ok=True)
            with open(self.financials_path(p), "w", encoding="utf-8") as f:
                json.dump(financials_record, f, ensure_ascii=False, indent=2)

            metrics_dir = os.path.join(self.folder, "metrics")
            os.makedirs(metrics_dir, exist_ok=True)
            metrics_record = {
                "stock_code": self.stock_code,
                "period": p,
                "end_date": target_item.get("end_date", ""),
                "yoy_revenue": period_metrics.get("yoy_revenue"),
                "yoy_net_profit": period_metrics.get("yoy_net_profit"),
                "yoy_eps": period_metrics.get("yoy_eps"),
                "qoq_revenue": period_metrics.get("qoq_revenue"),
                "qoq_net_profit": period_metrics.get("qoq_net_profit"),
                "eps_qoq": period_metrics.get("eps_qoq"),
                "revenue_trend": period_metrics.get("revenue_trend"),
                "net_profit_trend": period_metrics.get("net_profit_trend"),
                "eps_trend": period_metrics.get("eps_trend"),
                "pe_dynamic_est": period_metrics.get("pe_dynamic_est"),
                "pe_ttm": period_metrics.get("pe_ttm"),
                "pe": period_metrics.get("pe"),
                "pb": period_metrics.get("pb"),
                "ps_ttm": period_metrics.get("ps_ttm"),
                "dv_ttm": period_metrics.get("dv_ttm"),
                "eps_annual_est": period_metrics.get("eps_annual_est"),
                "roe": period_metrics.get("roe"),
                "gross_margin": period_metrics.get("gross_margin"),
                "financial_score": period_metrics.get("financial_score"),
                "financial_score_breakdown": period_metrics.get("financial_score_breakdown"),
                "calculated_at": datetime.now().strftime("%Y-%m-%dT%H:%M:%S+08:00"),
            }
            with open(self.metrics_path(p), "w", encoding="utf-8") as f:
                json.dump(metrics_record, f, ensure_ascii=False, indent=2)
            saved_any = True

        if saved_any:
            existing = self.load_meta()
            if existing:
                existing["last_updated"] = datetime.now().strftime("%Y-%m-%d")
                self.save_meta(existing)

    def load_history(self, limit: int = 8) -> List[Dict]:
        """
        加载历史季度指标（按时间倒序）

        Returns:
            [{period, metrics_record}, ...]
        """
        metrics_dir = os.path.join(self.folder, "metrics")
        if not os.path.exists(metrics_dir):
            return []

        files = [f for f in os.listdir(metrics_dir) if f.endswith("_metrics.json")]
        records = []
        for fname in files:
            try:
                with open(os.path.join(metrics_dir, fname), "r", encoding="utf-8") as f:
                    data = json.load(f)
                    records.append(
                        {
                            "period": data.get("period", fname.replace("_metrics.json", "")),
                            "metrics": data,
                        }
                    )
            except Exception:
                continue

        def period_sort_key(r):
            p = r.get("period", "")
            parts = p.split("_")
            if len(parts) == 2:
                try:
                    return (int(parts[0]), int(parts[1].replace("Q", "")))
                except Exception:
                    pass
            return (0, 0)

        records.sort(key=period_sort_key, reverse=True)
        return records[:limit]

    def get_latest_period(self) -> Optional[str]:
        """获取最新已存档的季度"""
        history = self.load_history(limit=1)
        return history[0]["period"] if history else None

    def needs_update(self, tushare_income: List[Dict]) -> bool:
        """
        检查是否需要更新

        Args:
            tushare_income: 从 Tushare 获取的最新利润表数据

        Returns:
            True if 最新季度尚未存档，需要更新
        """
        latest_period, _ = latest_period_from_list(tushare_income)
        if not latest_period:
            return False
        existing = self.get_latest_period()
        if not existing:
            return True
        return latest_period > existing

    def save_report(self, report_path: str):
        """
        将研报复制一份到股票文件夹

        Args:
            report_path: 原始研报路径（如 reports/600519_20260320_0235.md）
        """
        if not os.path.exists(report_path):
            return
        fname = os.path.basename(report_path)
        dest = self.reports_path(fname)
        if os.path.exists(dest):
            return
        try:
            with open(report_path, "r", encoding="utf-8") as src:
                content = src.read()
            with open(dest, "w", encoding="utf-8") as dst:
                dst.write(content)
        except Exception:
            pass

    def build_tracking_summary(self, limit: int = 4) -> str:
        """
        构建追踪摘要 Markdown 文本，用于插入研报

        Args:
            limit: 显示最近 N 期

        Returns:
            Markdown 格式的追踪表格字符串
        """
        history = self.load_history(limit=limit)
        if not history:
            return ""

        meta = self.load_meta()
        stock_name = (
            self.stock_name or meta.get("stock_name", self.stock_code) if meta else self.stock_code
        )

        lines = [
            f"## 📈 追踪历史（{stock_name}）\n",
            "| 季度 | 营收YoY | 净利润YoY | EPS YoY | ROE | 基本面分 |",
            "|------|---------|-----------|--------|-----|---------|",
        ]

        def _pct_cell(v):
            if v is None:
                return "—"
            try:
                x = float(v)
                if x >= 0:
                    return f"+{x:.1f}%"
                return f"{x:.1f}%"
            except (TypeError, ValueError):
                return "—"

        for record in history:
            m = record.get("metrics", {})
            period = record.get("period", "?")
            yoy_rev = _pct_cell(m.get("yoy_revenue"))
            yoy_np = _pct_cell(m.get("yoy_net_profit"))
            yoy_eps = _pct_cell(m.get("yoy_eps"))
            roe = f"{m['roe']:.1f}%" if m.get("roe") is not None else "—"
            fs = f"{m['financial_score']:.0f}" if m.get("financial_score") is not None else "—"
            lines.append(f"| {period} | {yoy_rev} | {yoy_np} | {yoy_eps} | {roe} | {fs} |")

        if len(history) >= 2:
            curr = history[0].get("metrics", {})
            prev = history[1].get("metrics", {})
            rev_trend = curr.get("revenue_trend", "")
            np_trend = curr.get("net_profit_trend", "")
            trend_desc = []
            if rev_trend == "accelerating":
                trend_desc.append("营收增速加快 ✅")
            elif rev_trend == "decelerating":
                trend_desc.append("营收增速放缓 ⚠️")
            if np_trend == "accelerating":
                trend_desc.append("净利润增速加快 ✅")
            elif np_trend == "decelerating":
                trend_desc.append("净利润增速放缓 ⚠️")
            if trend_desc:
                lines.append(f"\n**趋势**: {' | '.join(trend_desc)}")

        return "\n".join(lines)
