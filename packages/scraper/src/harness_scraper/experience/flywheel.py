"""一键飞轮：提案 → 独立审查 → 晋升裁决，全部由冻结配置驱动。"""

from __future__ import annotations

import asyncio
from pathlib import Path

from pydantic import BaseModel, ConfigDict

from harness_scraper.experience.agents import propose_patch_with_llm, review_patch_with_llm
from harness_scraper.experience.config import load_gate_config
from harness_scraper.experience.gaps import load_gaps
from harness_scraper.experience.ledger import LabelRecord
from harness_scraper.experience.promotion import PromotionJob, PromotionReport, run_promotion
from harness_scraper.experience.review import ReviewVerdict


class FlywheelJob(BaseModel):
    model_config = ConfigDict(extra="forbid")

    gap_id: str
    gaps: str
    ontology: str
    rules: str
    config: str
    candidate_dir: str
    review_out: str
    event: str
    negative_events: list[str]
    snapshots: str
    baseline: str
    recovered: list[LabelRecord]
    bundle_root: str
    consistency: float
    baseline_consistency: float | None = None
    fixtures: str | None = None


def run_flywheel(job: FlywheelJob, apply: bool) -> PromotionReport:
    """串联提案、审查与晋升；任一环节失败即不晋升。"""
    config = load_gate_config(Path(job.config))
    matched = [item for item in load_gaps(Path(job.gaps)) if item.gap_id == job.gap_id]
    if not matched:
        raise ValueError("gap_not_found")

    patch = asyncio.run(
        propose_patch_with_llm(
            matched[0],
            Path(job.ontology),
            Path(job.rules),
            Path(job.config),
            config,
        )
    )
    candidate_dir = Path(job.candidate_dir)
    candidate_dir.mkdir(parents=True, exist_ok=True)
    for name, text in (
        ("ontology.yaml", patch.ontology_text),
        ("rules.yaml", patch.rules_text),
        ("gate.yaml", patch.config_text),
    ):
        (candidate_dir / name).write_text(text, encoding="utf-8")

    verdict: ReviewVerdict = asyncio.run(review_patch_with_llm(patch, config))
    review_out = Path(job.review_out)
    review_out.parent.mkdir(parents=True, exist_ok=True)
    review_out.write_text(verdict.model_dump_json(), encoding="utf-8")

    promotion = PromotionJob(
        bundle_root=job.bundle_root,
        candidate_dir=job.candidate_dir,
        review=verdict,
        event=job.event,
        negative_events=job.negative_events,
        snapshots=job.snapshots,
        ledger=job.baseline,
        baseline=job.baseline,
        recovered=job.recovered,
        consistency=job.consistency,
        baseline_consistency=job.baseline_consistency,
        config=job.config,
        fixtures=job.fixtures,
        baseline_ontology=job.ontology,
        baseline_rules=job.rules,
    )
    return run_promotion(promotion, apply)
