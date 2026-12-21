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
