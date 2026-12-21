"""跨模型结构化一致率测试：固定字段、固定模型集、空泛输出判不一致。"""

from __future__ import annotations

import json
from argparse import Namespace

from harness_scraper.cli import DEFAULT_GATE_CONFIG, cmd_consistency
from harness_scraper.experience import (
    EventDocument,
    ModelOutput,
    compute_consistency,
    load_gate_config,
)
from test_experience_gate import _event_fixture

MODELS = (
    "opencode-go/hy4-flash",
    "opencode-go/deepseek-v4.1-flash",
    "opencode-go/hy4",
)


def _outputs(event: EventDocument, fixture_id: str, mutate=None) -> list[ModelOutput]:
    results = []
    for index, model in enumerate(MODELS):
        item = event.model_copy(deep=True)
        if mutate and index == 2:
            mutate(item)
        results.append(ModelOutput(model=model, fixture_id=fixture_id, event=item))
    return results


def test_consistency_counts_only_exact_field_matches(tmp_path):
    config = load_gate_config(DEFAULT_GATE_CONFIG)
    event_path, _ = _event_fixture(tmp_path)
    event = EventDocument.model_validate(json.loads(event_path.read_text(encoding="utf-8")))

    outputs = _outputs(event, "a")
    outputs += _outputs(
        event,
        "b",
        mutate=lambda item: item.facts.__setattr__("amount", 1),
    )
    report = compute_consistency(outputs, config)
    assert report.fixtures == 2
    assert report.matched == 1
    assert report.S == 0.5
    assert "b|facts.amount" in report.mismatches


def test_missing_model_and_short_rationale_are_inconsistent(tmp_path):
    config = load_gate_config(DEFAULT_GATE_CONFIG)
    event_path, _ = _event_fixture(tmp_path)
    event = EventDocument.model_validate(json.loads(event_path.read_text(encoding="utf-8")))

    def shorten(item):
        item.judgment.rationale = "短"

    outputs = _outputs(event, "missing")[:2]
    outputs += _outputs(event, "short", mutate=shorten)
    report = compute_consistency(outputs, config)
    assert "missing|opencode-go/hy4" in report.missing
    assert "short|rationale" in report.mismatches
    assert report.matched == 0


def test_consistency_cli_outputs_report(tmp_path, capsys):
    event_path, _ = _event_fixture(tmp_path)
    event = EventDocument.model_validate(json.loads(event_path.read_text(encoding="utf-8")))
    outputs_path = tmp_path / "outputs.json"
    payload = [item.model_dump(mode="json") for item in _outputs(event, "cli")]
    outputs_path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    args = Namespace(
        outputs=str(outputs_path),
        config=str(DEFAULT_GATE_CONFIG),
        bundle_root=None,
        out=None,
    )
    assert cmd_consistency(args) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["S"] == 1.0
    assert payload["matched"] == 1


def test_consistency_run_regenerates_outputs_from_fixed_samples(tmp_path, monkeypatch):
    import asyncio

    from harness_scraper.cli import (
        DEFAULT_FIXTURES,
        DEFAULT_ONTOLOGY,
        DEFAULT_RULES,
    )
    from harness_scraper.experience import agents as agents_module
    from harness_scraper.experience import consistency as consistency_module
    from harness_scraper.experience import extract as extract_module
    from harness_scraper.experience.fixtures import load_fixtures

    record = next(
        item
        for item in load_fixtures(DEFAULT_FIXTURES)
        if item.expected_pass
        and item.label is not None
        and item.event.signal == "hk_stock_connect_inflow"
        and item.event.facts.event_date < "2026-06-01"
    )
    import yaml

    fixtures_path = tmp_path / "fixtures.jsonl"
    fixtures_path.write_text(record.model_dump_json() + "\n", encoding="utf-8")
    config_data = yaml.safe_load(DEFAULT_GATE_CONFIG.read_text(encoding="utf-8"))
    config_data["metrics"]["consistency_fixture_ids"] = [record.fixture_id]
    config_path = tmp_path / "gate.yaml"
    config_path.write_text(
        yaml.safe_dump(config_data, sort_keys=False, allow_unicode=True), encoding="utf-8"
    )
    payload = record.event.model_dump(mode="json")

    monkeypatch.setattr(agents_module, "_client", lambda model: object())

    async def fake_call(client, prompt, system, attempts=2):
        return [payload]

    monkeypatch.setattr(extract_module, "call_json_array", fake_call)
    outputs_path = tmp_path / "outputs.json"
    report_path = tmp_path / "consistency.json"
    report = asyncio.run(
        consistency_module.run_consistency(
            fixtures_path,
            DEFAULT_ONTOLOGY,
            DEFAULT_RULES,
            config_path,
            outputs_path,
            report_path,
        )
    )
    assert report["S"] == 1.0
    assert report["fixtures"] == 1
    assert report["matched"] == 1
    assert report["errors"] == []
    assert len(json.loads(outputs_path.read_text(encoding="utf-8"))) == 3
    assert json.loads(report_path.read_text(encoding="utf-8"))["S"] == 1.0


def test_default_config_freezes_consistency_samples():
    config = load_gate_config(DEFAULT_GATE_CONFIG)
    assert config.metrics.consistency_fixture_ids == [
        "pos-hk_stock_connect_inflow-00",
        "pos-buyback_wave-00",
        "pos-ipo_supply_expansion-00",
        "pos-policy_regulatory_easing-00",
    ]
