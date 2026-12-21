"""P2 晋升：候选资产校验、审计健康、整体版本目录原子切换与回退。"""

from __future__ import annotations

import hashlib
import json
import os
from dataclasses import dataclass
from pathlib import Path

from pydantic import BaseModel, ConfigDict

from harness_scraper.experience.assets import AssetError, load_assets
from harness_scraper.experience.config import load_gate_config
from harness_scraper.experience.evalsets import EvalSample, split_eval_sets
from harness_scraper.experience.fixtures import evaluate_fixtures
from harness_scraper.experience.gate import collect_related_event_ids, validate_event
from harness_scraper.experience.ledger import LabelRecord, load_ledger
from harness_scraper.experience.metrics import bootstrap_delta, compute_metrics
from harness_scraper.experience.models import GateCheck
from harness_scraper.experience.review import ReviewVerdict, validate_review


class PromotionJob(BaseModel):
    model_config = ConfigDict(extra="forbid")

    bundle_root: str
    candidate_dir: str
    review: ReviewVerdict
    event: str
    negative_events: list[str]
    snapshots: str
    ledger: str
    baseline: str
    recovered: list[LabelRecord]
    consistency: float
    baseline_consistency: float | None = None
    config: str
    fixtures: str | None = None
    baseline_ontology: str | None = None
    baseline_rules: str | None = None


@dataclass(frozen=True)
class PromotionReport:
    ok: bool
    version: int | None
    checks: list[GateCheck]
    errors: list[str]
    audit_health: str


def _check(check_id: str, passed: bool, detail: str) -> GateCheck:
    return GateCheck(id=check_id, passed=passed, detail=detail)


def _digest(paths: list[Path]) -> str:
    hasher = hashlib.sha256()
    for path in sorted(paths):
        hasher.update(path.name.encode("utf-8"))
        hasher.update(path.read_bytes())
    return hasher.hexdigest()


def _switch_current(root: Path, target: Path) -> None:
    temp = root / "current.tmp"
    if temp.exists() or temp.is_symlink():
        temp.unlink()
    temp.symlink_to(target)
    os.replace(temp, root / "current")


def initialize_bundle(root: Path, ontology_path: Path, rules_path: Path, config_path: Path) -> Path:
    """创建 v1 基线版本目录并指向 current；已存在则不改动。"""
    version_dir = root / "v" / "000001"
    if version_dir.exists():
        return version_dir
    version_dir.mkdir(parents=True)
    files = {
        "ontology.yaml": ontology_path.read_bytes(),
        "rules.yaml": rules_path.read_bytes(),
        "gate.yaml": config_path.read_bytes(),
    }
    for name, content in files.items():
        (version_dir / name).write_bytes(content)
    payload = {"version": 1, "digest": _digest(list(version_dir.glob("*.yaml")))}
    (version_dir / "baseline.json").write_text(
        json.dumps(payload, sort_keys=True),
        encoding="utf-8",
    )
    if not (root / "current").exists() and not (root / "current").is_symlink():
        _switch_current(root, version_dir)
    return version_dir


def rollback(root: Path, version: int) -> None:
    """把 current 指回指定版本目录；版本不存在即拒绝。"""
    target = root / "v" / f"{version:06d}"
    if not target.is_dir():
        raise ValueError(f"version_not_found: {version}")
    _switch_current(root, target)


def _record_audit_result(
    root: Path, version: int, degraded: bool, degradation_runs: int
) -> str:
    history_path = root / "audit_history.json"
    history: dict = {"degraded_streak": 0, "versions": []}
    if history_path.exists():
        history = json.loads(history_path.read_text(encoding="utf-8"))
    streak = int(history.get("degraded_streak", 0)) + 1 if degraded else 0
    history["degraded_streak"] = streak
    versions = history.setdefault("versions", [])
    versions.append({"version": version, "degraded": degraded, "degraded_streak": streak})
    history["versions"] = versions[-10:]
    temp = root / ".audit_history.tmp"
    temp.write_text(json.dumps(history, sort_keys=True), encoding="utf-8")
    os.replace(temp, history_path)
    if streak >= degradation_runs:
        frozen_path = root / "frozen.json"
        temp_frozen = root / ".frozen.tmp"
        temp_frozen.write_text(
            json.dumps(
                {
                    "reason": "audit_degraded",
                    "version": version,
                    "degraded_streak": streak,
                },
                sort_keys=True,
            ),
            encoding="utf-8",
        )
        os.replace(temp_frozen, frozen_path)
    return "degraded" if degraded else "ok"


def _next_version(root: Path) -> int:
    versions = [int(path.name) for path in (root / "v").glob("*") if path.name.isdigit()]
    return max(versions, default=0) + 1


def run_promotion(job: PromotionJob, apply: bool) -> PromotionReport:
    """按冻结配置裁决补丁；apply=False 只返回裁决结果。"""
    root = Path(job.bundle_root)
    config = load_gate_config(Path(job.config))
    checks: list[GateCheck] = []
    errors: list[str] = []

    review_errors = validate_review(job.review, config)
    checks.append(_check("REVIEW_INDEPENDENT", not review_errors, ",".join(review_errors) or "ok"))
    errors.extend(review_errors)
    if (root / "frozen.json").exists():
        errors.append("promotion_frozen")
        checks.append(_check("AUDIT_FREEZE", False, "promotion_frozen"))

    candidate_dir = Path(job.candidate_dir)
    candidate_ontology = candidate_dir / "ontology.yaml"
    candidate_rules = candidate_dir / "rules.yaml"
    try:
        load_assets(candidate_ontology, candidate_rules)
        checks.append(_check("ASSET_SCHEMA", True, "ok"))
    except (AssetError, OSError, ValueError) as exc:
        checks.append(_check("ASSET_SCHEMA", False, str(exc)[:80]))
        errors.append("asset_invalid")

    event_path = Path(job.event)
    snapshots = Path(job.snapshots)
    if candidate_ontology.is_file() and candidate_rules.is_file():
        known_event_ids = collect_related_event_ids(
            [event_path, *(Path(item) for item in job.negative_events)]
        )
        event_report = validate_event(
            event_path, snapshots, candidate_ontology, candidate_rules, known_event_ids
        )
        checks.append(
            _check("GAP_RESOLVED", event_report.ok, ",".join(event_report.errors) or "ok")
        )
        if not event_report.ok:
            errors.append("gap_not_resolved")
        negative_failures = 0
        for negative in job.negative_events:
            negative_report = validate_event(
                Path(negative),
                snapshots,
                candidate_ontology,
                candidate_rules,
                known_event_ids,
            )
            if not negative_report.ok:
                negative_failures += 1
        checks.append(
            _check(
                "NEGATIVE_NO_REGRESSION",
                negative_failures == len(job.negative_events),
                f"{negative_failures}/{len(job.negative_events)}",
            )
        )
        if negative_failures != len(job.negative_events):
            errors.append("negative_regression")

    baseline_audit_records: list[LabelRecord] = []
    candidate_audit_records: list[LabelRecord] = []
    if job.fixtures:
        baseline_ontology = Path(job.baseline_ontology or "")
        baseline_rules = Path(job.baseline_rules or "")
        if not baseline_ontology.is_file() or not baseline_rules.is_file():
            checks.append(_check("FIXTURE_GOLDEN", False, "baseline_assets_missing"))
            errors.append("baseline_assets_missing")
            baseline_records = []
            candidates = []
        elif candidate_ontology.is_file() and candidate_rules.is_file():
            baseline_eval = evaluate_fixtures(
                Path(job.fixtures), baseline_ontology, baseline_rules, Path(job.config)
            )
            candidate_eval = evaluate_fixtures(
                Path(job.fixtures), candidate_ontology, candidate_rules, Path(job.config)
            )
            checks.append(
                _check(
                    "FIXTURE_GOLDEN",
                    candidate_eval.all_matched,
                    f"{candidate_eval.passed}/{len(candidate_eval.cases)}",
                )
            )
            if not candidate_eval.all_matched:
                errors.append("fixture_regression")
            baseline_records = baseline_eval.records
            candidates = candidate_eval.records
            baseline_audit_records = baseline_eval.audit_records
            candidate_audit_records = candidate_eval.audit_records
        else:
            baseline_records = []
            candidates = []
    else:
        baseline_records = load_ledger(Path(job.baseline))
        recovered_ids = {item.event_id for item in job.recovered}
        candidates = [
            item for item in baseline_records if item.event_id not in recovered_ids
        ] + job.recovered
    candidate_score = compute_metrics(candidates, config, consistency=job.consistency)
    if not candidates or not baseline_records:
        checks.append(_check("DELTA_CI", False, "no_paired_samples"))
        errors.append("no_paired_samples")
    else:
        ci = bootstrap_delta(
            candidates,
            baseline_records,
            config,
            job.consistency,
            job.baseline_consistency or job.consistency,
        )
        checks.append(_check("DELTA_CI", ci.lower > 0, f"lower={ci.lower:.4f}"))
        if ci.lower <= 0:
            errors.append("no_measurable_improvement")
    hard_ok = (
        candidate_score.coverage >= config.metrics.coverage_min
        and candidate_score.invalid_rate <= config.metrics.invalid_rate_max
        and job.consistency >= config.metrics.consistency_min
    )
    checks.append(_check("HARD_LIMITS", hard_ok, "coverage/invalid_rate/consistency"))
    if not hard_ok:
        errors.append("hard_limits_failed")

    report = PromotionReport(
        ok=not errors,
        version=None,
        checks=sorted(checks, key=lambda item: item.id),
        errors=sorted(set(errors)),
        audit_health="not_evaluated",
    )
    if not report.ok or not apply:
        return report

    version = _next_version(root)
    version_dir = root / "v" / f"{version:06d}"
    version_dir.mkdir(parents=True, exist_ok=False)
    for name in ("ontology.yaml", "rules.yaml", "gate.yaml"):
        (version_dir / name).write_bytes((candidate_dir / name).read_bytes())
    baseline_payload: dict[str, object] = {
        "version": version,
        "digest": _digest(list(version_dir.glob("*.yaml"))),
    }
    if job.fixtures and Path(job.fixtures).is_file():
        fixtures_bytes = Path(job.fixtures).read_bytes()
        (version_dir / "fixtures.jsonl").write_bytes(fixtures_bytes)
        baseline_payload["fixtures_digest"] = hashlib.sha256(fixtures_bytes).hexdigest()
    (version_dir / "baseline.json").write_text(
        json.dumps(baseline_payload, sort_keys=True), encoding="utf-8"
    )
    _switch_current(root, version_dir)

    audit_health = "not_evaluated"
    if job.fixtures:
        audit_before = baseline_audit_records
        audit_after = candidate_audit_records
    else:
        samples = [
            EvalSample(item.event_id, item.as_of, item.signal, item.source_grade)
            for item in baseline_records
        ]
        audit_ids = set(split_eval_sets(samples, config).audit_ids)
        audit_before = [item for item in baseline_records if item.event_id in audit_ids]
        audit_after = [item for item in candidates if item.event_id in audit_ids]
    if audit_before and audit_after:
        try:
            ci = bootstrap_delta(
                audit_after,
                audit_before,
                config,
                job.consistency,
                job.consistency,
            )
        except ValueError:
            audit_health = "not_evaluated"
        else:
            audit_health = _record_audit_result(
                root,
                version,
                ci.lower < 0,
                config.metrics.audit_degradation_runs,
            )
    return PromotionReport(
        ok=True,
        version=version,
        checks=report.checks,
        errors=[],
        audit_health=audit_health,
    )
