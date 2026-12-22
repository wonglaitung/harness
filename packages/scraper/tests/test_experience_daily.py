"""每日闭环测试：原文 → 事件 JSON，以及 T+10 标签回填。"""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path
from types import SimpleNamespace

import pytest
from harness_scraper.cli import DEFAULT_GATE_CONFIG, DEFAULT_ONTOLOGY, DEFAULT_RULES
from harness_scraper.experience import extract as extract_module
from harness_scraper.experience import extract_events, label_pending, load_gaps, load_ledger
from harness_scraper.experience import prices as prices_module
from harness_scraper.experience.assets import load_assets
from harness_scraper.experience.models import EventDocument

RAW = "财联社 2026-04-05 14:30 报道：港股通今日净流入 8.5亿港元，南向资金持续加仓。"


def _payload(quote: str = "8.5亿港元") -> dict:
    return {
        "signal": "hk_stock_connect_inflow",
        "suggested_signal": "hk_stock_connect_inflow",
        "subject": {"type": "stock", "code": "00700"},
        "facts": {
            "event_date": "2026-04-05",
            "effective_date": None,
            "amount": 850000000,
            "unit": "HKD",
            "source_grade": "A",
            "source_url": "https://www.cls.cn/detail/1",
            "as_of": "2026-04-05T16:00:00+08:00",
        },
        "judgment": {
            "direction": "看多",
            "macro_direction": "pause",
            "position_cap": 0.3,
            "horizon": 10,
            "abstain_reason": None,
            "rationale": "南向资金持续净流入且数据来自官方渠道，属于右侧确认信号。",
        },
        "evidence": [
            {
                "field": "amount",
                "quote": quote,
                "parsed_value": 850000000,
                "parser": "amount_regex_v1",
            },
            {
                "field": "event_date",
                "quote": "2026-04-05",
                "parsed_value": "2026-04-05",
                "parser": "date_iso_v1",
            },
        ],
        "unmapped": [],
        "findings": [],
        "conflicts": [],
    }


def _install_fake_llm(monkeypatch, payload: dict) -> None:
    class FakeClient:
        def __init__(self, model):
            self.model = model

        async def call(self, messages, system=None, **kwargs):
            return SimpleNamespace(content=json.dumps([payload], ensure_ascii=False))

    monkeypatch.setattr(extract_module, "_client", lambda model: FakeClient(model))


async def test_extract_writes_gate_approved_event(tmp_path, monkeypatch):
    _install_fake_llm(monkeypatch, _payload())
    report = await extract_events(
        raw_text=RAW,
        source_url="https://www.cls.cn/detail/1",
        day=date(2026, 4, 5),
        ontology_path=DEFAULT_ONTOLOGY,
        rules_path=DEFAULT_RULES,
        snapshot_dir=tmp_path / "snapshots",
        output_dir=tmp_path / "output",
        model_identifier="opencode-go/hy4-flash",
    )
    assert report.accepted == 1
    assert report.rejected == 0
    event_path = Path(report.written[0])
    event = EventDocument.model_validate(json.loads(event_path.read_text(encoding="utf-8")))
    amount = next(item for item in event.evidence if item.field == "amount")
    assert amount.quote == RAW[amount.locator.char_start : amount.locator.char_end]
    assert event.provenance.suggested_signal == "hk_stock_connect_inflow"

    again = await extract_events(
        raw_text=RAW,
        source_url="https://www.cls.cn/detail/1",
        day=date(2026, 4, 5),
        ontology_path=DEFAULT_ONTOLOGY,
        rules_path=DEFAULT_RULES,
        snapshot_dir=tmp_path / "snapshots",
        output_dir=tmp_path / "output",
        model_identifier="opencode-go/hy4-flash",
    )
    assert again.accepted == 0


async def test_extract_rejects_quote_not_in_snapshot(tmp_path, monkeypatch):
    _install_fake_llm(monkeypatch, _payload("9.9亿港元"))
    report = await extract_events(
        raw_text=RAW,
        source_url="https://www.cls.cn/detail/1",
        day=date(2026, 4, 5),
        ontology_path=DEFAULT_ONTOLOGY,
        rules_path=DEFAULT_RULES,
        snapshot_dir=tmp_path / "snapshots",
        output_dir=tmp_path / "output",
        model_identifier="opencode-go/hy4-flash",
    )
    assert report.accepted == 0
    assert report.rejected == 1
    assert any(item.startswith("event_schema_invalid") for item in report.errors)


async def test_extract_rejection_goes_to_gap_pool(tmp_path, monkeypatch):
    payload = _payload()
    payload["judgment"]["macro_direction"] = "hike_unended"
    payload["judgment"]["direction"] = "看多"
    _install_fake_llm(monkeypatch, payload)
    gaps_path = tmp_path / "gaps.jsonl"
    report = await extract_events(
        raw_text=RAW,
        source_url="https://www.cls.cn/detail/1",
        day=date(2026, 4, 5),
        ontology_path=DEFAULT_ONTOLOGY,
        rules_path=DEFAULT_RULES,
        snapshot_dir=tmp_path / "snapshots",
        output_dir=tmp_path / "output",
        model_identifier="opencode-go/hy4-flash",
        gaps_path=gaps_path,
    )
    assert report.rejected == 1
    gaps = load_gaps(gaps_path)
    assert any(item.gap_type == "gate_rejection" for item in gaps)
    assert any(item.detail == "macro_veto" and item.status == "rejected" for item in gaps)


def test_mined_signals_resolve_and_are_gated(tmp_path):
    from test_experience_gate import _event_fixture, _rewrite

    assets = load_assets(DEFAULT_ONTOLOGY, DEFAULT_RULES)
    allowed = set(assets.ontology.signals) | set(assets.ontology.alias_index)
    cases = {
        "港股 IPO 募资扩容": "ipo_supply_expansion",
        "内地政策松绑": "policy_regulatory_easing",
        "大股东减持公告": "share_reduction_placement",
        "业绩预告超预期": "earnings_release",
    }
    for raw_text, expected in cases.items():
        assert extract_module._normalize_signal(raw_text, {}, allowed) == expected

    event_path, snapshot_dir = _event_fixture(tmp_path)
    _rewrite(event_path, lambda data: data.update(signal="ipo_supply_expansion"))
    assert extract_module.validate_event(
        event_path, snapshot_dir, DEFAULT_ONTOLOGY, DEFAULT_RULES, frozenset()
    ).ok

    event_path, snapshot_dir = _event_fixture(tmp_path)

    def to_policy(data):
        data["signal"] = "policy_regulatory_easing"
        data["facts"]["effective_date"] = None

    _rewrite(event_path, to_policy)
    errors = extract_module.validate_event(
        event_path, snapshot_dir, DEFAULT_ONTOLOGY, DEFAULT_RULES, frozenset()
    ).errors
    assert "missing_effective_date" in errors


def test_label_pending_is_idempotent(tmp_path, monkeypatch):
    from test_experience_gate import _event_fixture

    monkeypatch.setattr(prices_module, "_trading_days_elapsed", lambda *args: 10)
    source, _ = _event_fixture(tmp_path)
    event = EventDocument.model_validate(json.loads(source.read_text(encoding="utf-8")))
    target = tmp_path / "output" / "2026-06-13" / "stocks"
    target.mkdir(parents=True)
    (target / "event.json").write_text(event.model_dump_json(), encoding="utf-8")

    monkeypatch.setattr(prices_module, "fetch_prices", lambda *args: (100.0, 112.0, 1000.0, 1050.0))
    ledger = tmp_path / "ledger.jsonl"
    report = label_pending(tmp_path / "output", ledger, DEFAULT_GATE_CONFIG, date(2026, 7, 15))
    assert report.labeled == 1
    records = load_ledger(ledger)
    assert len(records) == 1
    assert records[0].hit is True
    assert records[0].excess == pytest.approx(0.07)

    again = label_pending(tmp_path / "output", ledger, DEFAULT_GATE_CONFIG, date(2026, 7, 15))
    assert again.labeled == 0
    assert again.skipped == 1
    assert load_ledger(ledger) == records
