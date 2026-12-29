"""
FetchHKEXTool - SDK Tool for fetching HK stock market data via AkShare.

Uses AkShare's HK spot APIs with a source fallback chain:
1. stock_hk_spot_em (东方财富, 全市场)
2. stock_hk_main_board_spot_em (东方财富, 主板)
3. stock_hk_spot (新浪财经, 全市场)

Data-source failures are surfaced as tool errors instead of empty results, so
the agent can apply its own fallback (e.g. media sources) and label the report
accordingly.
"""

import asyncio
import logging
from typing import Any

import pandas as pd
from harness.tools.base import Tool, ToolContext
from harness.types import ToolResult

from harness_scraper.experience.tool_snapshots import save_tool_snapshot
from harness_scraper.tools.blocking import run_blocking_daemon

logger = logging.getLogger(__name__)

DEFAULT_VOLUME_THRESHOLD = 50_000_000
DEFAULT_PCT_THRESHOLD = 3.0
DEFAULT_LIMIT = 20

MAX_ATTEMPTS_PER_SOURCE = 2
SOURCE_BACKOFF_SECONDS = 1.0
SOURCE_TIMEOUT_SECONDS = 30.0
SOURCES = ("stock_hk_spot_em", "stock_hk_main_board_spot_em", "stock_hk_spot")
REQUIRED_COLUMNS = ("代码", "名称", "最新价", "涨跌幅", "成交额")


class FetchHKEXError(RuntimeError):
    """Raised when every HK spot data source fails."""


class FetchHKEXTool(Tool):
    """Fetch HK stock market data: real-time quotes, significant movements, high volume stocks."""

    capability = "read"
    idempotent = True
    timeout = 600.0

    #: 每个 session 的连续失败计数；连续 2 次后短路，避免模型反复重试。
    _consecutive_failures: dict[str, int]

    def __init__(self) -> None:
        self._consecutive_failures = {}

    @property
    def name(self) -> str:
        return "fetch_hkex"

    @property
    def description(self) -> str:
        return (
            "Fetch Hong Kong stock market data: real-time quotes, significant "
            "price movements, and high volume stocks. Uses AkShare with a "
            "multi-source fallback chain. If it fails twice in one run, stop "
            "retrying and fall back to media sources."
        )

    @property
    def input_schema(self) -> dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "volume_threshold": {
                    "type": "integer",
                    "description": "Minimum trading volume in HKD (default: 50000000 = 50M)",
                },
                "pct_threshold": {
                    "type": "number",
                    "description": "Minimum absolute price change % (default: 3.0)",
                },
                "limit": {
                    "type": "integer",
                    "description": "Maximum number of stocks to return (default: 20)",
                },
                "focus_codes": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": (
                        "Focus on specific stock codes (e.g., ['00700', '03690']); "
                        "thresholds are bypassed for these codes"
                    ),
                },
            },
        }

    async def execute(
        self,
        arguments: dict[str, Any],
        context: ToolContext,
    ) -> ToolResult:
        session_key = getattr(context, "session_id", None) or "default"
        if self._consecutive_failures.get(session_key, 0) >= 2:
            return ToolResult(
                tool_call_id="",
                success=False,
                content="",
                error=(
                    "fetch_hkex degraded after 2 consecutive failures in this run; "
                    "do not retry, use media sources and label the report unverified"
                ),
            )

        volume_threshold = arguments.get("volume_threshold", DEFAULT_VOLUME_THRESHOLD)
        pct_threshold = arguments.get("pct_threshold", DEFAULT_PCT_THRESHOLD)
        limit = arguments.get("limit", DEFAULT_LIMIT)
        focus_codes = arguments.get("focus_codes", [])

        try:
            stocks = await self._fetch_hk_stocks(
                volume_threshold=volume_threshold,
                pct_threshold=pct_threshold,
                focus_codes=focus_codes,
                limit=limit,
            )
            self._consecutive_failures.pop(session_key, None)
            content = self._format_stocks(stocks)
            save_tool_snapshot(content, "fetch_hkex", "akshare:hk_spot", session_key)
            return ToolResult(
                tool_call_id="",
                success=True,
                content=content,
            )
        except FetchHKEXError as e:
            logger.error("HK spot data unavailable: %s", e)
            self._consecutive_failures[session_key] = (
                self._consecutive_failures.get(session_key, 0) + 1
            )
            return ToolResult(
                tool_call_id="",
                success=False,
                content="",
                error=str(e),
            )
        except Exception as e:
            logger.error("Failed to fetch HK stock data: %s", e)
            self._consecutive_failures[session_key] = (
                self._consecutive_failures.get(session_key, 0) + 1
            )
            return ToolResult(
                tool_call_id="",
                success=False,
                content="",
                error=f"Failed to fetch HK stock data: {type(e).__name__}: {e}",
            )

    async def _fetch_hk_stocks(
        self,
        volume_threshold: int,
        pct_threshold: float,
        focus_codes: list[str],
        limit: int,
    ) -> list[dict]:
        errors: list[str] = []
        df = pd.DataFrame()

        for source in SOURCES:
            for attempt in range(MAX_ATTEMPTS_PER_SOURCE):
                candidate: pd.DataFrame | None = None
                try:
                    raw = await run_blocking_daemon(
                        self._get_hk_spot_data,
                        source,
                        timeout=SOURCE_TIMEOUT_SECONDS,
                    )
                    candidate = self._normalize_columns(raw)
                except Exception as e:
                    errors.append(f"{source}: {type(e).__name__}: {e}")

                if candidate is not None and not candidate.empty:
                    df = candidate
                    break
                if candidate is not None and candidate.empty:
                    errors.append(f"{source}: empty dataframe")

                if attempt + 1 < MAX_ATTEMPTS_PER_SOURCE:
                    await asyncio.sleep(SOURCE_BACKOFF_SECONDS * (attempt + 1))

            if not df.empty:
                break

        if df.empty:
            raise FetchHKEXError(
                "All HK spot data sources failed; fall back to media sources and label "
                "the report as unverified. Attempts: " + " | ".join(errors[-6:])
            )

        df = self._clean_dataframe(df)

        if focus_codes:
            df = df[df["代码"].isin(focus_codes)]
            if df.empty:
                raise FetchHKEXError(
                    f"focus_codes not found in HK spot data: {focus_codes}"
                )
            df = df.sort_values("成交额", ascending=False).head(limit)
        else:
            df = df[df["成交额"] >= volume_threshold]
            df = df[df["涨跌幅"].abs() >= pct_threshold]
            df = df.sort_values("成交额", ascending=False).head(limit)

        stocks = []
        for _, row in df.iterrows():
            stocks.append({
                "code": row["代码"],
                "name": row["名称"],
                "price": row["最新价"],
                "pct_change": row["涨跌幅"],
                "volume": row["成交额"],
                "turnover_rate": row.get("换手率", 0),
                "url": f"https://guba.eastmoney.com/list,hk{row['代码']}.html",
            })

        return stocks

    def _get_hk_spot_data(self, source: str) -> pd.DataFrame:
        try:
            import akshare as ak
        except ImportError as e:
            raise FetchHKEXError("akshare not installed. Run: pip install akshare") from e

        fetch = getattr(ak, source, None)
        if fetch is None:
            raise FetchHKEXError(f"akshare does not provide source: {source}")
        return fetch()

    def _normalize_columns(self, df: pd.DataFrame) -> pd.DataFrame:
        if df is None or df.empty:
            return pd.DataFrame()

        df = df.copy()
        if "名称" not in df.columns and "中文名称" in df.columns:
            df = df.rename(columns={"中文名称": "名称"})

        missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
        if missing:
            raise FetchHKEXError(f"data source missing columns: {missing}")

        if "换手率" not in df.columns:
            df["换手率"] = 0
        return df

    def _clean_dataframe(self, df: pd.DataFrame) -> pd.DataFrame:
        df = df.copy()
        for col in ("成交额", "涨跌幅", "最新价", "换手率"):
            df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0)
        return df

    def _format_stocks(self, stocks: list[dict]) -> str:
        if not stocks:
            return "No significant HK stock movements found matching criteria."

        lines = ["## 港股异动监控\n"]

        for stock in stocks:
            direction = "📈" if stock["pct_change"] > 0 else "📉"
            lines.append(f"### {direction} {stock['name']} ({stock['code']}.HK)")
            lines.append(f"- 最新价: {stock['price']:.2f} 港元")
            lines.append(f"- 涨跌幅: **{stock['pct_change']:.2f}%**")
            lines.append(f"- 成交额: {stock['volume'] / 1_000_000:.1f} 百万港元")
            if stock.get("turnover_rate"):
                lines.append(f"- 换手率: {stock['turnover_rate']:.2f}%")
            lines.append(f"- 股吧: {stock['url']}")
            lines.append("")

        lines.append(f"\n**共 {len(stocks)} 只个股发生显著异动，请结合宏观消息面分析。**")

        return "\n".join(lines)
