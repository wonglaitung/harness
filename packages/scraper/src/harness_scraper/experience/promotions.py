"""账本到晋升的自动串联：为新标签对应的开放缺口生成可审阅的晋升任务。"""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from pydantic import ValidationError

from harness_scraper.experience.flywheel import FlywheelJob
from harness_scraper.experience.gaps import load_gaps
from harness_scraper.experience.ledger import LabelRecord, serialize_ledger
from harness_scraper.experience.models import EventDocument


@dataclass(frozen=True)
class PromotionDrafts:
    jobs: list[Path]
    baselines: list[Path]
    skipped: int


def _find_event(events_dir: Path, event_id: str) -> Path | None:
    for path in sorted(events_dir.glob("*/stocks/*.json")):
        try:
            event = EventDocument.model_validate(json.loads(path.read_text(encoding="utf-8")))
        except (OSError, UnicodeDecodeError, ValueError, ValidationError):
            continue
        if event.event_id == event_id:
            return path
    return None


def build_promotion_jobs(
    before: list[LabelRecord],
    after: list[LabelRecord],
    new_ids: list[str],
    gaps_path: Path,
    events_dir: Path,
    promotions_dir: Path,
    config_path: Path,
    ontology_path: Path,
    rules_path: Path,
    bundle_root: Path,
    snapshots_dir: Path,
    today: date,
    consistency: float = 0.0,
    baseline_consistency: float | None = None,
) -> PromotionDrafts:
    """只为「新标签 + 开放缺口」生成任务草稿；实际晋升仍由 flywheel 的 gate 裁决。"""
    open_by_event = {item.event_id: item for item in load_gaps(gaps_path) if item.status == "open"}
    new_records = [item for item in after if item.event_id in set(new_ids)]
    jobs: list[Path] = []
    baselines: list[Path] = []
    skipped = 0

    for record in sorted(new_records, key=lambda item: item.event_id):
        gap = open_by_event.get(record.event_id)
        event_path = _find_event(events_dir, record.event_id)
        if gap is None or event_path is None:
            skipped += 1
            continue
        job_dir = promotions_dir / today.isoformat() / record.event_id.replace("|", "_")
        job_dir.mkdir(parents=True, exist_ok=True)
        baseline_path = job_dir / "baseline.jsonl"
        baseline_path.write_text(serialize_ledger(before) + "\n", encoding="utf-8")
        job = FlywheelJob(
            gap_id=gap.gap_id,
            gaps=str(gaps_path),
            ontology=str(ontology_path),
            rules=str(rules_path),
            config=str(config_path),
            candidate_dir=str(job_dir / "candidate"),
            review_out=str(job_dir / "review.json"),
            event=str(event_path),
            negative_events=[],
            snapshots=str(snapshots_dir),
            baseline=str(baseline_path),
            recovered=new_records,
            bundle_root=str(bundle_root),
            consistency=consistency,
            baseline_consistency=baseline_consistency,
            fixtures=str(Path(config_path).parent / "fixtures.jsonl"),
        )
        job_path = job_dir / "job.json"
        payload = json.dumps(job.model_dump(mode="json"), sort_keys=True, ensure_ascii=False)
        job_path.write_text(payload, encoding="utf-8")
        jobs.append(job_path)
        baselines.append(baseline_path)
    return PromotionDrafts(jobs=jobs, baselines=baselines, skipped=skipped)
