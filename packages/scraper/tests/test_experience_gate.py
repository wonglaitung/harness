"""P0 闸门测试：格式/事实/逻辑三维拦截、重放一致性与结构化日志。"""

from __future__ import annotations

import hashlib
import json
from argparse import Namespace
from pathlib import Path

import pytest
import yaml
from harness.tools import PermissionSet
from harness.tools.base import ToolContext
from harness_scraper.agent import IntelAgent
from harness_scraper.cli import DEFAULT_ONTOLOGY, DEFAULT_RULES, cmd_gate_event
from harness_scraper.config import ScraperConfig
from harness_scraper.experience import AssetError, load_assets, validate_event
from harness_scraper.goal_agent import GoalAgent

SNAPSHOT_TEXT = "财联社 2026-06-13 14:30 报道：港股通今日净流入 8.5亿港元，南向资金持续加仓。"


def _event_fixture(tmp_path: Path) -> tuple[Path, Path]:
    snapshot_dir = tmp_path / "snapshots" / "snap-001"
    snapshot_dir.mkdir(parents=True, exist_ok=True)
    snapshot_path = snapshot_dir / "snapshot.txt"
    snapshot_path.write_text(SNAPSHOT_TEXT, encoding="utf-8")
    meta = {
        "url": "https://www.cls.cn/detail/1",
        "fetched_at": "2026-06-13T15:00:00+08:00",
        "sha256": hashlib.sha256(snapshot_path.read_bytes()).hexdigest(),
        "encoding": "utf-8",
        "char_count": len(SNAPSHOT_TEXT),
    }
    (snapshot_dir / "snapshot.meta.json").write_text(json.dumps(meta), encoding="utf-8")

    amount_quote = "8.5亿港元"
    amount_start = SNAPSHOT_TEXT.index(amount_quote)
    date_start = SNAPSHOT_TEXT.index("2026-06-13")
    event = {
        "event_id": "hkflow|00700|2026-06-13|cls-1",
        "signal": "hk_stock_connect_inflow",
        "subject": {"type": "stock", "code": "00700"},
        "facts": {
            "event_date": "2026-06-13",
            "effective_date": None,
            "amount": 850000000,
            "unit": "HKD",
            "source_grade": "A",
            "source_url": "https://www.cls.cn/detail/1",
            "as_of": "2026-06-13T16:00:00+08:00",
        },
        "evidence": [
            {
                "field": "amount",
                "snapshot_id": "snap-001",
                "locator": {
                    "char_start": amount_start,
                    "char_end": amount_start + len(amount_quote),
                },
                "quote": amount_quote,
                "parsed_value": 850000000,
                "parser": "amount_regex_v1",
            },
            {
                "field": "event_date",
                "snapshot_id": "snap-001",
                "locator": {"char_start": date_start, "char_end": date_start + len("2026-06-13")},
                "quote": "2026-06-13",
                "parsed_value": "2026-06-13",
                "parser": "date_iso_v1",
            },
        ],
        "judgment": {
            "direction": "看多",
            "macro_direction": "pause",
            "position_cap": 0.3,
            "horizon": 10,
            "abstain_reason": None,
            "rationale": "南向资金持续净流入且数据来自官方渠道，属于可执行的右侧确认信号。",
        },
        "links": [],
        "unmapped": [],
        "findings": [],
        "conflicts": [],
        "provenance": {
            "model": "test-model",
            "prompt_hash": "hash-1",
            "skill_version": "0.1.0",
            "run_id": "run-1",
            "asset_version": "test",
            "rule_id": "hkflow_pause_a",
            "effective_date_required": False,
        },
    }
    event_path = tmp_path / "event.json"
    event_path.write_text(json.dumps(event, ensure_ascii=False), encoding="utf-8")
    return event_path, tmp_path / "snapshots"


def _validate(event_path: Path, snapshot_dir: Path):
    return validate_event(event_path, snapshot_dir, DEFAULT_ONTOLOGY, DEFAULT_RULES, frozenset())


def _rewrite(event_path: Path, mutate) -> None:
    data = json.loads(event_path.read_text(encoding="utf-8"))
    mutate(data)
    event_path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")


def test_valid_event_passes_and_replay_is_deterministic(tmp_path):
    event_path, snapshot_dir = _event_fixture(tmp_path)
    first = _validate(event_path, snapshot_dir)
    second = _validate(event_path, snapshot_dir)

    assert first.ok
    assert first.errors == []
    first_json = json.dumps(first.model_dump(), sort_keys=True, ensure_ascii=False)
    second_json = json.dumps(second.model_dump(), sort_keys=True, ensure_ascii=False)
    assert first_json == second_json


def test_quote_and_value_mismatch_are_rejected(tmp_path):
    event_path, snapshot_dir = _event_fixture(tmp_path)
    _rewrite(event_path, lambda data: data["evidence"][0].update(quote="9.9亿港元"))
    quote_report = _validate(event_path, snapshot_dir)
    assert "evidence_quote_mismatch" in quote_report.errors

    event_path, snapshot_dir = _event_fixture(tmp_path)
    _rewrite(event_path, lambda data: data["evidence"][0].update(parsed_value=1))
    declared_report = _validate(event_path, snapshot_dir)
    assert "evidence_declared_value_mismatch" in declared_report.errors

    event_path, snapshot_dir = _event_fixture(tmp_path)
    _rewrite(event_path, lambda data: data["facts"].update(amount=1))
    fact_report = _validate(event_path, snapshot_dir)
    assert "evidence_value_mismatch" in fact_report.errors


def test_snapshot_hash_mismatch_is_rejected(tmp_path):
    event_path, snapshot_dir = _event_fixture(tmp_path)
    snapshot_path = snapshot_dir / "snap-001" / "snapshot.txt"
    snapshot_path.write_text(SNAPSHOT_TEXT + "篡改", encoding="utf-8")
    report = _validate(event_path, snapshot_dir)
    assert "snapshot_hash_mismatch" in report.errors


def test_source_grade_and_macro_gate_are_enforced(tmp_path):
    event_path, snapshot_dir = _event_fixture(tmp_path)
    _rewrite(event_path, lambda data: data["facts"].update(source_grade="B"))
    assert "source_grade_downgrade" in _validate(event_path, snapshot_dir).errors

    event_path, snapshot_dir = _event_fixture(tmp_path)
    _rewrite(
        event_path,
        lambda data: data["judgment"].update(macro_direction="hike_unended", position_cap=0.9),
    )
    errors = _validate(event_path, snapshot_dir).errors
    assert "macro_veto" in errors
    assert "position_cap_exceeded" in errors


def test_structured_log_records_decision_without_raw_content(tmp_path, capsys):
    event_path, snapshot_dir = _event_fixture(tmp_path)
    log_path = tmp_path / "events.jsonl"
    args = Namespace(
        event=str(event_path),
        snapshots=str(snapshot_dir),
        ontology=str(DEFAULT_ONTOLOGY),
        rules=str(DEFAULT_RULES),
        events_dir=str(tmp_path / "output"),
        run_id="replay-1",
        log=str(log_path),
        no_log=False,
        json=True,
    )
    assert cmd_gate_event(args) == 0
    capsys.readouterr()

    lines = log_path.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 1
    record = json.loads(lines[0])
    assert record["decision"] == "pass"
    assert record["run_id"] == "replay-1"
    assert record["event_id"] == "hkflow|00700|2026-06-13|cls-1"
    assert "8.5亿港元" not in lines[0]


def test_temperature_is_passed_to_harness(monkeypatch):
    captured: list[float] = []

    class FakeHarness:
        def __init__(self, **kwargs):
            captured.append(kwargs["temperature"])

    monkeypatch.setattr("harness_scraper.agent.AgentHarness", FakeHarness)
    IntelAgent(config=ScraperConfig())

    monkeypatch.setattr("harness_scraper.goal_agent.AgentHarness", FakeHarness)
    GoalAgent(config=ScraperConfig())

    assert captured == [0.1, 0.1]


def test_alias_conflict_is_a_hard_failure(tmp_path):
    ontology = tmp_path / "ontology.yaml"
    ontology.write_text(
        "version: 2\n"
        "signals:\n"
        "  a:\n    aliases: [重复别名]\n"
        "  b:\n    aliases: [重复别名]\n"
        "nodes: {}\n"
        "relations: []\n"
        "macro_caps:\n  pause: 0.3\n",
        encoding="utf-8",
    )
    with pytest.raises(AssetError, match="alias_conflict"):
        load_assets(ontology, DEFAULT_RULES)


def test_relations_are_loaded_and_gate_uses_them(tmp_path):
    assets = load_assets(DEFAULT_ONTOLOGY, DEFAULT_RULES)
    assert "source_grade" in assets.ontology.requires_by_signal["hk_stock_connect_inflow"]
    assert "effective_date" in assets.ontology.requires_by_signal["game_license"]
    assert "game_license" in assets.ontology.effective_date_signals
    assert "hk_stock_connect_inflow" not in assets.ontology.effective_date_signals

    ontology = yaml.safe_load(DEFAULT_ONTOLOGY.read_text(encoding="utf-8"))
    ontology["relations"] = [
        rel
        for rel in ontology["relations"]
        if not (
            rel["from"] == "signal.hk_stock_connect_inflow"
            and rel["to"] == "condition.source_grade"
        )
    ]
    modified = tmp_path / "ontology.yaml"
    modified.write_text(
        yaml.safe_dump(ontology, sort_keys=False, allow_unicode=True), encoding="utf-8"
    )

    event_path, snapshot_dir = _event_fixture(tmp_path)
    _rewrite(event_path, lambda data: data["facts"].update(source_grade="B"))
    known = frozenset()
    default_report = validate_event(
        event_path, snapshot_dir, DEFAULT_ONTOLOGY, DEFAULT_RULES, known
    )
    assert "source_grade_downgrade" in default_report.errors
    modified_report = validate_event(
        event_path, snapshot_dir, modified, DEFAULT_RULES, known
    )
    assert modified_report.ok


def test_relation_references_must_exist(tmp_path):
    ontology = yaml.safe_load(DEFAULT_ONTOLOGY.read_text(encoding="utf-8"))
    ontology["relations"].append(
        {
            "type": "requires",
            "from": "signal.hk_stock_connect_inflow",
            "to": "condition.nonexistent",
        }
    )
    path = tmp_path / "ontology.yaml"
    path.write_text(
        yaml.safe_dump(ontology, sort_keys=False, allow_unicode=True), encoding="utf-8"
    )
    with pytest.raises(AssetError, match="relation_unknown_condition"):
        load_assets(path, DEFAULT_RULES)


async def test_one_pager_still_renders(tmp_path, monkeypatch):
    from harness_scraper.tools import SaveOnePagerTool

    module = "harness_scraper.tools.save_one_pager"
    monkeypatch.setattr(f"{module}.DEFAULT_OUTPUT_DIR", tmp_path)
    monkeypatch.setattr(f"{module}.MEMORY_PATH", tmp_path / "MEMORY.md")
    context = ToolContext(
        session_id="smoke",
        working_directory=tmp_path,
        permissions=PermissionSet.full_access(),
    )
    arguments = {
        "title": "腾讯 - 回购",
        "content": "# 腾讯控股\n\n回购公告内容",
        "domain": "stocks",
        "filename": "00700",
    }
    result = await SaveOnePagerTool().execute(arguments, context)
    assert result.success
    assert list(tmp_path.glob("*/stocks/00700.md"))


def test_transmission_relations_are_required(tmp_path):
    assets = load_assets(DEFAULT_ONTOLOGY, DEFAULT_RULES)
    assert assets.ontology.transmits_via["hk_stock_connect_inflow"] == (
        "hk_stock_connect_inflow",
    )
    assert assets.ontology.transmissions["buyback_wave"]["chain"] == [
        "基本面",
        "每股价值",
        "估值",
    ]
    ontology = yaml.safe_load(DEFAULT_ONTOLOGY.read_text(encoding="utf-8"))
    ontology["relations"] = [
        rel
        for rel in ontology["relations"]
        if not (
            rel["type"] == "transmits_via"
            and rel["from"] == "signal.hk_stock_connect_inflow"
        )
    ]
    path = tmp_path / "ontology.yaml"
    path.write_text(
        yaml.safe_dump(ontology, sort_keys=False, allow_unicode=True), encoding="utf-8"
    )
    with pytest.raises(AssetError, match="signal_missing_transmission"):
        load_assets(path, DEFAULT_RULES)


def test_link_references_must_be_closed(tmp_path):
    event_path, snapshot_dir = _event_fixture(tmp_path)
    _rewrite(event_path, lambda data: data.update(links=["hkflow|00700|2026-06-12|prev"]))
    report = validate_event(
        event_path,
        snapshot_dir,
        DEFAULT_ONTOLOGY,
        DEFAULT_RULES,
        frozenset({"hkflow|00700|2026-06-12|prev"}),
    )
    assert report.ok
    missing = validate_event(
        event_path, snapshot_dir, DEFAULT_ONTOLOGY, DEFAULT_RULES, frozenset()
    )
    assert "link_not_found" in missing.errors

    _rewrite(event_path, lambda data: data.update(links=[data["event_id"]]))
    self_report = validate_event(
        event_path,
        snapshot_dir,
        DEFAULT_ONTOLOGY,
        DEFAULT_RULES,
        frozenset({"hkflow|00700|2026-06-13|cls-1"}),
    )
    assert "self_link" in self_report.errors


def test_conflict_grade_resolution_and_downgrade(tmp_path):
    event_path, snapshot_dir = _event_fixture(tmp_path)

    def resolved(data):
        data["conflicts"] = [
            {
                "field": "amount",
                "values": ["850000000", "900000000"],
                "source_grades": ["A", "B"],
            }
        ]

    _rewrite(event_path, resolved)
    assert _validate(event_path, snapshot_dir).ok

    def tied(data):
        resolved(data)
        data["conflicts"][0]["source_grades"] = ["A", "A"]

    _rewrite(event_path, tied)
    assert "unresolved_conflict" in _validate(event_path, snapshot_dir).errors

    def low_grade(data):
        data["conflicts"] = [
            {
                "field": "amount",
                "values": ["850000000", "900000000"],
                "source_grades": ["B", "C"],
            }
        ]

    _rewrite(event_path, low_grade)
    assert "conflict_grade_mismatch" in _validate(event_path, snapshot_dir).errors


def test_extraction_downgrades_equal_grade_conflict(tmp_path):
    from datetime import date

    from harness_scraper.experience.extract import _build_event

    event_path, _ = _event_fixture(tmp_path)
    data = json.loads(event_path.read_text(encoding="utf-8"))
    data["conflicts"] = [
        {
            "field": "amount",
            "values": ["850000000", "900000000"],
            "source_grades": ["A", "A"],
        }
    ]
    assets = load_assets(DEFAULT_ONTOLOGY, DEFAULT_RULES)
    event = _build_event(
        data,
        "snap-001",
        SNAPSHOT_TEXT,
        date(2026, 6, 13),
        "https://www.cls.cn/detail/1",
        "test-model",
        "run-1",
        set(assets.ontology.signals),
        {"A"},
        frozenset(),
        asset_version="test",
        rule_slices=(),
        alias_index={},
    )
    assert event.judgment.direction == "待验证"
    assert event.judgment.position_cap == 0.0
    assert "冲突" in (event.judgment.abstain_reason or "")


def test_rules_experience_envelope_is_validated(tmp_path):
    rules = yaml.safe_load(DEFAULT_RULES.read_text(encoding="utf-8"))
    del rules["experience"]
    missing = tmp_path / "rules-missing.yaml"
    missing.write_text(
        yaml.safe_dump(rules, sort_keys=False, allow_unicode=True), encoding="utf-8"
    )
    with pytest.raises(AssetError, match="rules_missing_experience"):
        load_assets(DEFAULT_ONTOLOGY, missing)

    rules["experience"] = {
        "sample_window": ["2026-03-31", "2026-05-31"],
        "sample_count": -1,
        "source": "x",
        "metric_spec": "y",
    }
    invalid = tmp_path / "rules-invalid.yaml"
    invalid.write_text(
        yaml.safe_dump(rules, sort_keys=False, allow_unicode=True), encoding="utf-8"
    )
    with pytest.raises(AssetError, match="rules_invalid_experience_sample_count"):
        load_assets(DEFAULT_ONTOLOGY, invalid)


def test_subject_type_and_code_are_strict(tmp_path):
    from datetime import date

    from harness_scraper.experience.extract import _build_event

    event_path, _ = _event_fixture(tmp_path)
    base = json.loads(event_path.read_text(encoding="utf-8"))
    assets = load_assets(DEFAULT_ONTOLOGY, DEFAULT_RULES)
    args = (
        "snap-001",
        SNAPSHOT_TEXT,
        date(2026, 6, 13),
        "https://www.cls.cn/detail/1",
        "test-model",
        "run-1",
        set(assets.ontology.signals),
        {"A"},
        frozenset(),
    )

    unknown = dict(base, subject={"type": "company", "code": "00700"})
    with pytest.raises(ValueError, match="subject_type_invalid"):
        _build_event(unknown, *args, asset_version="test", rule_slices=(), alias_index={})

    missing = dict(base, subject={"type": "stock", "code": "  "})
    with pytest.raises(ValueError, match="subject_code_missing"):
        _build_event(missing, *args, asset_version="test", rule_slices=(), alias_index={})

    event = _build_event(
        dict(base, subject={"type": "stock", "code": " 00700 "}),
        *args,
        asset_version="test",
        rule_slices=(),
        alias_index={},
    )
    assert event.subject.type == "stock"
    assert event.subject.code == "00700"


def test_rule_slice_and_asset_version_are_provenance(tmp_path):
    from datetime import date

    from harness_scraper.experience.extract import _build_event

    event_path, _ = _event_fixture(tmp_path)
    data = json.loads(event_path.read_text(encoding="utf-8"))
    assets = load_assets(DEFAULT_ONTOLOGY, DEFAULT_RULES)
    event = _build_event(
        data,
        "snap-001",
        SNAPSHOT_TEXT,
        date(2026, 6, 13),
        "https://www.cls.cn/detail/1",
        "test-model",
        "run-1",
        set(assets.ontology.signals),
        {"A"},
        frozenset(),
        asset_version="v000001",
        rule_slices=assets.rules.slices,
        alias_index=assets.ontology.alias_index,
    )
    assert event.provenance.asset_version == "v000001"
    assert event.provenance.rule_id == "hkflow_pause_a"
    assert event.provenance.effective_date_required is False


def test_amount_and_date_parser_variants(tmp_path):
    from datetime import date

    from harness_scraper.experience.gate import _parse_amount, _parse_date

    assert _parse_amount("8.5亿港元") == 850000000
    assert _parse_amount("4.97亿") == 497000000
    assert _parse_amount("314港元") == 314
    assert _parse_amount("3,554.5M") == 3554500000
    assert _parse_amount("1.2B") == 1200000000
    assert _parse_date("2026/12/22") == "2026-12-22"
    assert _parse_date("2026年4月5日") == "2026-04-05"

    event_path, _ = _event_fixture(tmp_path)
    data = json.loads(event_path.read_text(encoding="utf-8"))
    data["facts"]["amount"] = 3554500000
    data["facts"]["unit"] = "HKD"
    data["evidence"][0].update(
        quote="3554.5M",
        parsed_value=3554500000,
        parser="amount_regex_v1",
    )
    raw = SNAPSHOT_TEXT + " 成交额 3554.5M"
    assets = load_assets(DEFAULT_ONTOLOGY, DEFAULT_RULES)
    from harness_scraper.experience.extract import _build_event

    event = _build_event(
        data,
        "snap-001",
        raw,
        date(2026, 6, 13),
        "https://www.cls.cn/detail/1",
        "test-model",
        "run-1",
        set(assets.ontology.signals),
        {"A"},
        frozenset(),
        asset_version="test",
        rule_slices=assets.rules.slices,
        alias_index=assets.ontology.alias_index,
    )
    assert event.facts.amount == 3554500000
    assert event.evidence[0].quote == "3554.5M"


def test_rule_slices_validate_duplicate_and_unknown_signal(tmp_path):
    rules = yaml.safe_load(DEFAULT_RULES.read_text(encoding="utf-8"))
    rules["slices"].append(dict(rules["slices"][0]))
    duplicate = tmp_path / "duplicate.yaml"
    duplicate.write_text(
        yaml.safe_dump(rules, sort_keys=False, allow_unicode=True), encoding="utf-8"
    )
    with pytest.raises(AssetError, match="rules_invalid_slice_id"):
        load_assets(DEFAULT_ONTOLOGY, duplicate)

    rules = yaml.safe_load(DEFAULT_RULES.read_text(encoding="utf-8"))
    rules["slices"][0]["signal"] = "unknown_signal"
    unknown = tmp_path / "unknown.yaml"
    unknown.write_text(
        yaml.safe_dump(rules, sort_keys=False, allow_unicode=True), encoding="utf-8"
    )
    with pytest.raises(AssetError, match="rule_slice_unknown_signal"):
        load_assets(DEFAULT_ONTOLOGY, unknown)


def test_signal_alias_is_canonicalized_before_rule_match(tmp_path):
    from datetime import date

    from harness_scraper.experience.extract import _build_event

    assets = load_assets(DEFAULT_ONTOLOGY, DEFAULT_RULES)
    data = {
        "signal": "南向资金净流入",
        "subject": {"type": "stock", "code": "00700"},
        "facts": {
            "event_date": "2026-06-13",
            "source_grade": "A",
            "amount": 850000000,
            "unit": "HKD",
        },
        "judgment": {
            "direction": "看多",
            "macro_direction": "pause",
            "position_cap": 0.3,
            "horizon": 10,
            "abstain_reason": None,
            "rationale": "港股通净流入且来源等级为A，作为右侧确认信号观察。",
        },
    }
    event = _build_event(
        data,
        "snap-001",
        "公告 2026-06-13",
        date(2026, 6, 13),
        "https://www.cls.cn/detail/1",
        "test-model",
        "run-1",
        set(assets.ontology.signals) | set(assets.ontology.alias_index),
        {"A"},
        frozenset(),
        asset_version="test",
        rule_slices=assets.rules.slices,
        alias_index=assets.ontology.alias_index,
    )
    assert event.signal == "hk_stock_connect_inflow"
    assert event.provenance.rule_id == "hkflow_pause_a"


def test_month_day_evidence_uses_event_year_and_passes_gate(tmp_path):
    from datetime import date

    from harness_scraper.experience.extract import _build_event
    from harness_scraper.experience.gate import _parse_month_day

    assert _parse_month_day("12-22 快照") == "12-22"
    assert _parse_month_day("12月22日") == "12-22"
    snapshot_text = "公告 12-22：港股通今日净流入 8.5亿港元"
    snap_dir = tmp_path / "snapshots" / "snap-001"
    snap_dir.mkdir(parents=True)
    (snap_dir / "snapshot.txt").write_text(snapshot_text, encoding="utf-8")
    (snap_dir / "snapshot.meta.json").write_text(
        json.dumps(
            {
                "url": "https://www.cls.cn/detail/1",
                "fetched_at": "2026-12-22T16:00:00+08:00",
                "sha256": hashlib.sha256(snapshot_text.encode("utf-8")).hexdigest(),
                "encoding": "utf-8",
                "char_count": len(snapshot_text),
            }
        ),
        encoding="utf-8",
    )
    data = {
        "signal": "hk_stock_connect_inflow",
        "subject": {"type": "stock", "code": "00700"},
        "facts": {
            "event_date": "2026-12-22",
            "source_grade": "A",
            "amount": 850000000,
            "unit": "HKD",
        },
        "judgment": {
            "direction": "看多",
            "macro_direction": "pause",
            "position_cap": 0.3,
            "horizon": 10,
            "abstain_reason": None,
            "rationale": "港股通净流入且来源等级为A，作为右侧确认信号观察。",
        },
        "evidence": [{"field": "event_date", "quote": "12-22"}],
    }
    assets = load_assets(DEFAULT_ONTOLOGY, DEFAULT_RULES)
    event = _build_event(
        data,
        "snap-001",
        snapshot_text,
        date(2026, 12, 22),
        "https://www.cls.cn/detail/1",
        "test-model",
        "run-1",
        set(assets.ontology.signals),
        {"A"},
        frozenset(),
        asset_version="test",
        rule_slices=assets.rules.slices,
        alias_index=assets.ontology.alias_index,
    )
    assert event.evidence[0].parser == "date_month_day_v1"
    event_path = tmp_path / "event.json"
    event_path.write_text(event.model_dump_json(), encoding="utf-8")
    report = validate_event(
        event_path, tmp_path / "snapshots", DEFAULT_ONTOLOGY, DEFAULT_RULES, frozenset()
    )
    assert report.ok, report.errors


def test_stock_subject_code_is_normalized_and_invalid_rejected(tmp_path):
    from datetime import date

    from harness_scraper.experience.extract import _build_event

    assets = load_assets(DEFAULT_ONTOLOGY, DEFAULT_RULES)
    base = {
        "signal": "hk_stock_connect_inflow",
        "facts": {
            "event_date": "2026-12-22",
            "source_grade": "A",
            "amount": 850000000,
            "unit": "HKD",
        },
        "judgment": {
            "direction": "看多",
            "macro_direction": "pause",
            "position_cap": 0.3,
            "horizon": 10,
            "abstain_reason": None,
            "rationale": "港股通净流入且来源等级为A，作为右侧确认信号观察。",
        },
    }
    args = (
        "snap-001",
        "公告 2026-12-22 港股通净流入 8.5亿港元",
        date(2026, 12, 22),
        "https://www.cls.cn/detail/1",
        "test-model",
        "run-1",
        set(assets.ontology.signals),
        {"A"},
        frozenset(),
    )
    kwargs = {
        "asset_version": "test",
        "rule_slices": assets.rules.slices,
        "alias_index": assets.ontology.alias_index,
    }
    event = _build_event(
        dict(base, subject={"type": "stock", "code": "2513.HK"}), *args, **kwargs
    )
    assert event.subject.code == "02513"

    event = _build_event(
        dict(base, subject={"type": "sector", "code": "半导体"}), *args, **kwargs
    )
    assert event.subject.code == "半导体"

    with pytest.raises(ValueError, match="subject_code_invalid:stock"):
        _build_event(
            dict(base, subject={"type": "stock", "code": "腾讯"}), *args, **kwargs
        )

    with pytest.raises(ValueError, match="subject_code_missing:stock"):
        _build_event(
            dict(base, subject={"type": "stock", "code": ""}), *args, **kwargs
        )


def test_schema_error_detail_knows_pydantic_location():
    from harness_scraper.experience.extract import schema_error_detail
    from harness_scraper.experience.models import EventDocument
    from pydantic import ValidationError

    try:
        EventDocument.model_validate({})
    except ValidationError as exc:
        detail = schema_error_detail(exc)
    else:
        raise AssertionError("expected ValidationError")
    assert detail.startswith("event_id:")
    assert "missing" in detail
    assert "\n" not in detail
