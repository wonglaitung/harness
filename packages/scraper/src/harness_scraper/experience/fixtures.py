"""冻结夹具：原文快照 + golden 事件 + 正负例，以及可复算评测。"""

from __future__ import annotations

import hashlib
import json
import tempfile
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict

from harness_scraper.experience.config import load_gate_config
from harness_scraper.experience.evalsets import is_audit_event
from harness_scraper.experience.gate import validate_event
from harness_scraper.experience.ledger import LabelRecord
from harness_scraper.experience.models import EventDocument


class FixtureLabel(BaseModel):
    model_config = ConfigDict(extra="forbid")

    sample_class: Literal["valid", "abstain", "invalid"]
    hit: bool
    adverse: bool
    excess: float


class FixtureRecord(BaseModel):
    model_config = ConfigDict(extra="forbid")

    fixture_id: str
    snapshot_id: str
    snapshot_text: str
    fetched_at: str
    source_url: str
    expected_pass: bool
    expected_errors: list[str]
    label: FixtureLabel | None = None
    event: EventDocument


@dataclass(frozen=True)
class FixtureCase:
    fixture_id: str
    ok: bool
    expected_pass: bool
    matched: bool
    errors: list[str]


@dataclass(frozen=True)
class FixtureEvalReport:
    cases: list[FixtureCase]
    records: list[LabelRecord]
    audit_records: list[LabelRecord]
    all_matched: bool
    passed: int
    failed: int


def load_fixtures(path: Path) -> list[FixtureRecord]:
    records = [
        FixtureRecord.model_validate(json.loads(line))
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    return sorted(records, key=lambda item: item.fixture_id)


def materialize_fixtures(
    records: list[FixtureRecord], root: Path
) -> tuple[Path, Path]:
    snapshots_dir = root / "snapshots"
    events_dir = root / "events"
    events_dir.mkdir(parents=True, exist_ok=True)
    for record in records:
        base = snapshots_dir / record.snapshot_id
        base.mkdir(parents=True, exist_ok=True)
        snapshot_path = base / "snapshot.txt"
        meta_path = base / "snapshot.meta.json"
        if not snapshot_path.exists():
            raw = record.snapshot_text.encode("utf-8")
            snapshot_path.write_text(record.snapshot_text, encoding="utf-8")
            meta = {
                "url": record.source_url,
                "fetched_at": record.fetched_at,
                "sha256": hashlib.sha256(raw).hexdigest(),
                "encoding": "utf-8",
                "char_count": len(record.snapshot_text),
            }
            meta_path.write_text(json.dumps(meta, sort_keys=True), encoding="utf-8")
        event_path = events_dir / f"{record.fixture_id}.json"
        event_path.write_text(record.event.model_dump_json(), encoding="utf-8")
    return snapshots_dir, events_dir


def _record_for(
    record: FixtureRecord,
    passed: bool,
    invalid_excess: float,
) -> LabelRecord | None:
    if record.label is None:
        return None
    event = record.event
    if passed:
        return LabelRecord(
            event_id=event.event_id,
            signal=event.signal,
            source_grade=event.facts.source_grade,
            as_of=date.fromisoformat(event.facts.event_date),
            decision_validity=True,
            sample_class=record.label.sample_class,
            hit=record.label.hit,
            adverse=record.label.adverse,
            excess=record.label.excess,
            source="fixture_gate",
        )
    return LabelRecord(
        event_id=event.event_id,
        signal=event.signal,
        source_grade=event.facts.source_grade,
        as_of=date.fromisoformat(event.facts.event_date),
        decision_validity=False,
        sample_class="invalid",
        hit=False,
        adverse=True,
        excess=invalid_excess,
        source="fixture_gate",
    )


def evaluate_fixtures(
    fixtures_path: Path,
    ontology_path: Path,
    rules_path: Path,
    config_path: Path,
) -> FixtureEvalReport:
    config = load_gate_config(config_path)
    records = load_fixtures(fixtures_path)
    cases: list[FixtureCase] = []
    eval_records: list[LabelRecord] = []
    audit_records: list[LabelRecord] = []
    known_event_ids = frozenset(item.event.event_id for item in records)
    with tempfile.TemporaryDirectory() as temp_dir:
        snapshots_dir, events_dir = materialize_fixtures(records, Path(temp_dir))
        for fixture in records:
            report = validate_event(
                events_dir / f"{fixture.fixture_id}.json",
                snapshots_dir,
                ontology_path,
                rules_path,
                known_event_ids,
            )
            actual = report.ok
            expected_errors = set(fixture.expected_errors)
            matched = actual == fixture.expected_pass and expected_errors <= set(report.errors)
            cases.append(
                FixtureCase(
                    fixture_id=fixture.fixture_id,
                    ok=actual,
                    expected_pass=fixture.expected_pass,
                    matched=matched,
                    errors=report.errors,
                )
            )
            record = _record_for(
                fixture, actual, config.label_spec.thresholds.invalid_excess
            )
            if record is not None:
                if is_audit_event(record.event_id, config, include_hash=False):
                    audit_records.append(record)
                else:
                    eval_records.append(record)
    passed = sum(1 for case in cases if case.ok)
    return FixtureEvalReport(
        cases=cases,
        records=sorted(eval_records, key=lambda item: item.event_id),
        audit_records=sorted(audit_records, key=lambda item: item.event_id),
        all_matched=all(case.matched for case in cases),
        passed=passed,
        failed=len(cases) - passed,
    )


def write_fixture_baseline(
    baseline_path: Path,
    fixtures_path: Path,
    report: FixtureEvalReport,
) -> None:
    payload = {
        "version": 1,
        "fixtures_digest": hashlib.sha256(fixtures_path.read_bytes()).hexdigest(),
        "fixture_count": len(report.cases),
        "passed": report.passed,
        "failed": report.failed,
        "all_matched": report.all_matched,
        "audit_records": len(report.audit_records),
        "cases": [
            {
                "fixture_id": case.fixture_id,
                "ok": case.ok,
                "expected_pass": case.expected_pass,
                "matched": case.matched,
                "errors": case.errors,
            }
            for case in sorted(report.cases, key=lambda item: item.fixture_id)
        ],
    }
    baseline_path.parent.mkdir(parents=True, exist_ok=True)
    baseline_path.write_text(
        json.dumps(payload, sort_keys=True, ensure_ascii=False), encoding="utf-8"
    )
