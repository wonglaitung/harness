from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

import harness_scraper.tools.fetch_hkex as fetch_hkex_module
from harness.tools.base import ToolContext
from harness.tools.permissions import PermissionSet
from harness_scraper.tools.fetch_hkex import FetchHKEXTool


def _context(tmp_path: Path) -> ToolContext:
    return ToolContext(
        session_id="test",
        working_directory=tmp_path,
        permissions=PermissionSet.full_access(),
    )


def _em_df() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {"代码": "00700", "名称": "腾讯控股", "最新价": 400.0, "涨跌幅": 5.0, "成交额": 100_000_000, "换手率": 1.2},
            {"代码": "09988", "名称": "阿里巴巴", "最新价": 80.0, "涨跌幅": -4.0, "成交额": 80_000_000, "换手率": 0.8},
            {"代码": "00001", "名称": "长和", "最新价": 40.0, "涨跌幅": 0.5, "成交额": 10_000, "换手率": 0.1},
        ]
    )


def _sina_df() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {"代码": "03690", "中文名称": "美团", "最新价": 120.0, "涨跌幅": 6.0, "成交额": 60_000_000},
        ]
    )


@pytest.fixture(autouse=True)
def _fast_retries(monkeypatch):
    monkeypatch.setattr(fetch_hkex_module, "MAX_ATTEMPTS_PER_SOURCE", 1)
    monkeypatch.setattr(fetch_hkex_module, "SOURCE_BACKOFF_SECONDS", 0)


async def test_primary_source_filters_and_formats(monkeypatch, tmp_path):
    import akshare as ak

    monkeypatch.setattr(ak, "stock_hk_spot_em", lambda: _em_df(), raising=False)

    result = await FetchHKEXTool().execute({}, _context(tmp_path))

    assert result.success is True
    assert "腾讯控股" in result.content
    assert "阿里巴巴" in result.content
    assert "长和" not in result.content


async def test_falls_back_to_sina_and_normalizes_columns(monkeypatch, tmp_path):
    import akshare as ak

    def _fail():
        raise RuntimeError("eastmoney unavailable")

    monkeypatch.setattr(ak, "stock_hk_spot_em", _fail, raising=False)
    monkeypatch.setattr(ak, "stock_hk_main_board_spot_em", _fail, raising=False)
    monkeypatch.setattr(ak, "stock_hk_spot", lambda: _sina_df(), raising=False)

    result = await FetchHKEXTool().execute({}, _context(tmp_path))

    assert result.success is True
    assert "美团" in result.content
    assert "03690.HK" in result.content


async def test_all_sources_fail_returns_error(monkeypatch, tmp_path):
    import akshare as ak

    def _fail():
        raise RuntimeError("network down")

    monkeypatch.setattr(ak, "stock_hk_spot_em", _fail, raising=False)
    monkeypatch.setattr(ak, "stock_hk_main_board_spot_em", _fail, raising=False)
    monkeypatch.setattr(ak, "stock_hk_spot", _fail, raising=False)

    result = await FetchHKEXTool().execute({}, _context(tmp_path))

    assert result.success is False
    assert "All HK spot data sources failed" in result.error
    assert "fall back to media sources" in result.error


async def test_no_movers_returns_success_empty(monkeypatch, tmp_path):
    import akshare as ak

    df = pd.DataFrame(
        [{"代码": "00001", "名称": "长和", "最新价": 40.0, "涨跌幅": 0.5, "成交额": 10_000, "换手率": 0.1}]
    )
    monkeypatch.setattr(ak, "stock_hk_spot_em", lambda: df, raising=False)

    result = await FetchHKEXTool().execute({}, _context(tmp_path))

    assert result.success is True
    assert "No significant HK stock movements" in result.content


async def test_focus_codes_bypass_thresholds(monkeypatch, tmp_path):
    import akshare as ak

    df = pd.DataFrame(
        [{"代码": "00700", "名称": "腾讯控股", "最新价": 400.0, "涨跌幅": 0.1, "成交额": 1_000, "换手率": 0}]
    )
    monkeypatch.setattr(ak, "stock_hk_spot_em", lambda: df, raising=False)

    result = await FetchHKEXTool().execute(
        {"focus_codes": ["00700"]}, _context(tmp_path)
    )

    assert result.success is True
    assert "腾讯控股" in result.content


async def test_focus_codes_missing_returns_error(monkeypatch, tmp_path):
    import akshare as ak

    monkeypatch.setattr(ak, "stock_hk_spot_em", lambda: _em_df(), raising=False)

    result = await FetchHKEXTool().execute(
        {"focus_codes": ["99999"]}, _context(tmp_path)
    )

    assert result.success is False
    assert "focus_codes not found" in result.error


def test_tool_timeout_covers_full_market_pull():
    tool = FetchHKEXTool()

    assert tool.capability == "read"
    assert tool.timeout == 600.0

async def test_circuit_breaker_after_two_failures(monkeypatch, tmp_path):
    tool = FetchHKEXTool()
    calls = {"n": 0}

    def boom(*args, **kwargs):
        calls["n"] += 1
        raise RuntimeError("network down")

    monkeypatch.setattr(tool, "_get_hk_spot_data", boom)
    monkeypatch.setattr(fetch_hkex_module, "SOURCE_BACKOFF_SECONDS", 0)

    for _ in range(2):
        result = await tool.execute({}, _context(tmp_path))
        assert result.success is False

    attempts_before_short_circuit = calls["n"]
    result = await tool.execute({}, _context(tmp_path))

    assert result.success is False
    assert "degraded after 2 consecutive failures" in result.error
    assert calls["n"] == attempts_before_short_circuit


async def test_success_resets_circuit_breaker(monkeypatch, tmp_path):
    tool = FetchHKEXTool()
    calls = {"n": 0}

    def boom(*args, **kwargs):
        calls["n"] += 1
        raise RuntimeError("network down")

    monkeypatch.setattr(tool, "_get_hk_spot_data", boom)
    monkeypatch.setattr(fetch_hkex_module, "SOURCE_BACKOFF_SECONDS", 0)

    await tool.execute({}, _context(tmp_path))

    monkeypatch.setattr(tool, "_get_hk_spot_data", lambda source: _em_df())
    ok = await tool.execute({"focus_codes": ["00700"]}, _context(tmp_path))
    assert ok.success is True

    # After a success the breaker resets, so the next failure hits the network again.
    monkeypatch.setattr(tool, "_get_hk_spot_data", boom)
    before = calls["n"]
    failed = await tool.execute({}, _context(tmp_path))
    assert failed.success is False
    assert calls["n"] > before
