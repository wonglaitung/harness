"""run_goal 报告资产化测试：提示词注入、工具快照、报告摄取。"""

from __future__ import annotations

import hashlib
import json
from datetime import date
from types import SimpleNamespace

from harness_scraper.cli import DEFAULT_GATE_CONFIG, DEFAULT_ONTOLOGY, DEFAULT_RULES
from harness_scraper.config import ScraperConfig
from harness_scraper.experience import agents as agents_module
from harness_scraper.experience import (
    build_asset_prompt,
    ingest_reports,
    load_ledger,
)
from harness_scraper.experience import prices as prices_module
from harness_scraper.experience import report as report_module
from harness_scraper.experience.extract import _build_event, call_json_array
from harness_scraper.experience.manifest import build_manifest, replay_manifest, write_manifest
from harness_scraper.experience.prices import label_pending
from harness_scraper.experience.tool_snapshots import save_tool_snapshot

SNAPSHOT_TEXT = "港交所公告 2026-04-05：腾讯控股大额回购 1.5亿港元，回购计划已生效。"


def test_asset_prompt_is_compact_and_versioned():
    prompt, digest = build_asset_prompt(DEFAULT_ONTOLOGY, DEFAULT_RULES)
    assert "hk_stock_connect_inflow" in prompt
    assert "宏观仓位上限" in prompt
    assert len(digest["projection"]) == 64
    assert digest["ontology"] != digest["rules"]


def test_tool_snapshot_requires_env(monkeypatch, tmp_path):
    monkeypatch.delenv("HARNESS_SNAPSHOT_DIR", raising=False)
    assert save_tool_snapshot("text", "fetch_hkex", "url", "s1") is None
    monkeypatch.setenv("HARNESS_SNAPSHOT_DIR", str(tmp_path / "snapshots"))
    snapshot_id = save_tool_snapshot(SNAPSHOT_TEXT, "fetch_hkex", "url", "s1")
    assert snapshot_id
    meta = json.loads((tmp_path / "snapshots" / snapshot_id / "snapshot.meta.json").read_text())
    assert meta["char_count"] == len(SNAPSHOT_TEXT)
    assert meta["fetched_at"]


async def test_goald_agent_accepts_asset_prompt(monkeypatch):
    captured: list[str] = []

    class FakeHarness:
        def __init__(self, **kwargs):
            captured.append(kwargs["system_prompt"])

    monkeypatch.setattr("harness_scraper.goal_agent.AgentHarness", FakeHarness)
    from harness_scraper.goal_agent import GoalAgent

    GoalAgent(config=ScraperConfig(), asset_prompt="ASSET-PROMPT")
    assert "ASSET-PROMPT" in captured[0]


async def test_call_llm_retries_with_backoff(monkeypatch):
    calls = []

    class FlakyClient:
        async def call(self, messages, system=None, **kwargs):
            calls.append(1)
            if len(calls) < 3:
                raise RuntimeError("timeout")
            return SimpleNamespace(content="ok")

    async def no_sleep(_seconds):
        return None

    monkeypatch.setattr(agents_module.asyncio, "sleep", no_sleep)
    response = await agents_module.call_llm(FlakyClient(), [{"role": "user", "content": "x"}])
    assert response.content == "ok"
    assert len(calls) == 3


def test_non_a_source_is_downgraded_to_abstain():
    payload = {
        "signal": "buyback_wave",
        "subject": {"type": "stock", "code": "00700"},
        "facts": {
            "event_date": "2026-04-05",
            "source_grade": "B",
            "amount": 150000000,
            "unit": "HKD",
        },
        "judgment": {
            "direction": "看多",
            "macro_direction": "pause",
            "position_cap": 0.3,
            "horizon": 10,
            "rationale": "媒体转述回购金额，缺少港交所原文，只能作为线索。",
        },
        "evidence": [],
    }
    event = _build_event(
        payload,
        "snap-1",
        "2026-04-05 回购 1.5亿港元",
        date(2026, 4, 5),
        "url",
        "model",
        "run",
        {"buyback_wave"},
        asset_version="test",
        rule_slices=(),
        alias_index={},
    )
    assert event.judgment.direction == "待验证"
    assert event.judgment.position_cap == 0
    assert event.judgment.abstain_reason


def test_label_pending_covers_report_events(tmp_path, monkeypatch):
    from test_experience_gate import _event_fixture

    monkeypatch.setattr(prices_module, "_trading_days_elapsed", lambda *args: 10)
    source, _ = _event_fixture(tmp_path)
    target = tmp_path / "report_events" / "2026-06-13" / "reports"
    target.mkdir(parents=True)
    (target / "event.json").write_text(source.read_text(encoding="utf-8"), encoding="utf-8")
    monkeypatch.setattr(
        prices_module, "fetch_prices", lambda *args: (100.0, 112.0, 1000.0, 1050.0)
    )
    ledger = tmp_path / "ledger.jsonl"
    result = label_pending(
        tmp_path / "output",
        ledger,
        DEFAULT_GATE_CONFIG,
        date(2026, 7, 15),
        report_events_dir=tmp_path / "report_events",
    )
    assert result.labeled == 1
    record = load_ledger(ledger)[0]
    assert record.source == "run_goal_report"
    assert record.context is not None
    assert record.context.rule_id == "hkflow_pause_a"
    assert record.context.asset_version == "test"
    assert record.context.abstain is False
    assert record.context.effective_date_present is False


async def test_report_ingest_writes_isolated_ledger(tmp_path, monkeypatch):
    reports_dir = tmp_path / "output" / "2026-04-05" / "stocks"
    reports_dir.mkdir(parents=True)
    (reports_dir / "alpha1-buyback.md").write_text(SNAPSHOT_TEXT, encoding="utf-8")
    snapshots_dir = tmp_path / "snapshots" / "snap-1"
    snapshots_dir.mkdir(parents=True)
    (snapshots_dir / "snapshot.txt").write_text(SNAPSHOT_TEXT, encoding="utf-8")
    (snapshots_dir / "snapshot.meta.json").write_text(
        json.dumps(
            {
                "url": "https://www.hkexnews.hk/example",
                "fetched_at": "2026-04-05T16:00:00+08:00",
                "sha256": hashlib.sha256(SNAPSHOT_TEXT.encode("utf-8")).hexdigest(),
                "encoding": "utf-8",
                "char_count": len(SNAPSHOT_TEXT),
            }
        ),
        encoding="utf-8",
    )

    payload = {
        "signal": "buyback_wave",
        "suggested_signal": "buyback_wave",
        "subject": {"type": "stock", "code": "00700"},
        "facts": {
            "event_date": "2026-04-05",
            "effective_date": None,
            "amount": 150000000,
            "unit": "HKD",
            "source_grade": "A",
            "source_url": "https://www.hkexnews.hk/example",
            "as_of": "2026-04-05T16:00:00+08:00",
        },
        "judgment": {
            "direction": "看多",
            "macro_direction": "pause",
            "position_cap": 0.3,
            "horizon": 10,
            "abstain_reason": None,
            "rationale": "港交所公告披露大额回购且计划已生效，属于可核验的公司行动信号。",
        },
        "evidence": [
            {
                "field": "amount",
                "quote": "1.5亿港元",
                "parsed_value": 150000000,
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

    seen_prompts: list[str] = []

    class FakeClient:
        def __init__(self, model):
            self.model = model

        async def call(self, messages, system=None, **kwargs):
            seen_prompts.append(messages[0]["content"])
            return SimpleNamespace(content=json.dumps([payload], ensure_ascii=False))

    monkeypatch.setattr(report_module, "_client", lambda model: FakeClient(model))
    monkeypatch.setattr(
        report_module, "fetch_prices", lambda *args: (100.0, 112.0, 1000.0, 1050.0)
    )
    ledger = tmp_path / "run_goal_ledger.jsonl"
    result = await ingest_reports(
        reports_dir=tmp_path / "output",
        snapshots_dir=tmp_path / "snapshots",
        config_path=DEFAULT_GATE_CONFIG,
        ontology_path=DEFAULT_ONTOLOGY,
        rules_path=DEFAULT_RULES,
        events_dir=tmp_path / "events",
        ledger_path=ledger,
        gaps_path=tmp_path / "gaps.jsonl",
        model_identifier="opencode-go/hy4-flash",
        today=date(2026, 7, 15),
    )
    assert result.reports == 1
    assert result.accepted == 1
    assert result.labeled == 1
    assert "可用的原文快照" in seen_prompts[0]
    assert SNAPSHOT_TEXT in seen_prompts[0]
    records = load_ledger(ledger)
    assert len(records) == 1
    assert records[0].source == "run_goal_report"
    assert list((tmp_path / "events" / "2026-04-05" / "reports").glob("*.json"))


async def test_call_json_array_repairs_invalid_json_once():
    responses = [
        SimpleNamespace(content="not json"),
        SimpleNamespace(content=json.dumps([{"signal": "buyback_wave"}])),
    ]
    calls: list[str] = []

    class RepairClient:
        async def call(self, messages, system=None, **kwargs):
            calls.append(messages[0]["content"])
            return responses.pop(0)

    items = await call_json_array(RepairClient(), "原始提示", "系统提示")
    assert items == [{"signal": "buyback_wave"}]
    assert len(calls) == 2
    assert "无法解析为 JSON 数组" in calls[1]


def test_manifest_replay_detects_event_drift(tmp_path):
    from test_experience_gate import _event_fixture

    event_path, snapshot_dir = _event_fixture(tmp_path)
    manifest = build_manifest(
        run_id="test-run",
        model="opencode-go/hy4-flash",
        snapshot_dir=snapshot_dir,
        event_paths=[str(event_path)],
        ontology_path=DEFAULT_ONTOLOGY,
        rules_path=DEFAULT_RULES,
        config_path=DEFAULT_GATE_CONFIG,
    )
    manifest_path = tmp_path / "manifest.json"
    write_manifest(manifest_path, manifest)
    assert replay_manifest(manifest_path) == {
        "events": 1,
        "mismatches": [],
        "ok": True,
    }
    data = json.loads(event_path.read_text(encoding="utf-8"))
    data["signal"] = "unknown_signal"
    event_path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    replay = replay_manifest(manifest_path)
    assert replay["ok"] is False
    assert replay["mismatches"] == [str(event_path)]


def test_tool_snapshot_meta_is_readable_by_gate(tmp_path, monkeypatch):
    from harness_scraper.experience.gate import _load_snapshot

    monkeypatch.setenv("HARNESS_SNAPSHOT_DIR", str(tmp_path / "snapshots"))
    snapshot_id = save_tool_snapshot(SNAPSHOT_TEXT, "fetch_hkex", "url", "s1")
    assert snapshot_id
    text, check = _load_snapshot(snapshot_id, tmp_path / "snapshots")
    assert check.passed
    assert text == SNAPSHOT_TEXT


def test_blocking_daemon_timeout_does_not_block():
    import asyncio
    import time

    from harness_scraper.tools.blocking import run_blocking_daemon

    start = time.monotonic()
    try:
        asyncio.run(run_blocking_daemon(time.sleep, 0.2, timeout=0.01))
    except TimeoutError:
        pass
    else:
        raise AssertionError("expected timeout")
    assert time.monotonic() - start < 0.15
