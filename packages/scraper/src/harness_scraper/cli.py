#!/usr/bin/env python3
"""
Harness Scraper CLI.

Usage:
    harness-scraper                           # Run with ai-intelligence skill (goal-driven)
    harness-scraper --skill hk-stocks-alpha   # Run with HK stocks skill
    harness-scraper eval-fixtures                 # Evaluate frozen fixture corpus
    harness-scraper report-ingest                 # run_goal reports → gated events
    harness-scraper import-legacy                 # Mine priors + rebuild legacy labels
    harness-scraper extract                       # News → structured events
    harness-scraper label-pending                 # Backfill T+10 price labels
    harness-scraper goal "extract 3 AI paradigms"  # Goal-driven execution
    harness-scraper agent "prompt"            # One-shot agent execution
    harness-scraper gate-event event.json     # Validate a structured event
    harness-scraper compute-labels cases.json # Compute frozen labels
    harness-scraper ledger-apply cases.json   # Upsert labels into ledger
    harness-scraper experience-report          # Report metrics (audit set excluded)
    harness-scraper propose <gap-id> --out dir # Ask LLM for an asset patch
    harness-scraper review <patch-id> <gap-id> # Ask reviewer LLM to adjudicate
    harness-scraper dashboard                  # Render read-only Markdown dashboard
    harness-scraper consistency outputs.json   # Compute cross-model consistency S
    harness-scraper capture-gaps event.json    # Capture gate rejections as gaps
    harness-scraper flywheel job.json --apply  # Propose → review → promote
    harness-scraper promote job.json --apply   # Promote a validated asset patch
    harness-scraper config                    # Create default config
    harness-scraper config --show             # Show current config
    harness-scraper skills                    # List available skills
"""

import argparse
import asyncio
import hashlib
import json
import logging
import os
import sys
from dataclasses import asdict
from datetime import date
from pathlib import Path

from harness import GoalStatus
from harness.tools import PermissionSet
from harness.tools.base import ToolContext

from harness_scraper.agent import IntelAgent
from harness_scraper.config import create_default_config_file, load_config
from harness_scraper.experience import emit_gate_event, validate_event
from harness_scraper.experience.acceptance import summarize_acceptance
from harness_scraper.experience.agents import propose_patch_with_llm, review_patch_with_llm
from harness_scraper.experience.ai_trends import (
    analyze_ai_trends,
    state_label,
    write_ai_trend_report,
)
from harness_scraper.experience.bundle import DEFAULT_BUNDLE_ROOT, current_assets
from harness_scraper.experience.capture import capture_gaps
from harness_scraper.experience.config import load_gate_config
from harness_scraper.experience.consistency import ModelOutput, compute_consistency, run_consistency
from harness_scraper.experience.dashboard import render_dashboard
from harness_scraper.experience.evalsets import EvalSample, split_eval_sets
from harness_scraper.experience.extract import extract_events
from harness_scraper.experience.fixtures import evaluate_fixtures, write_fixture_baseline
from harness_scraper.experience.flywheel import FlywheelJob, run_flywheel
from harness_scraper.experience.gaps import (
    GapRecord,
    load_gaps,
    mark_gap_resolved,
    record_gap_failure,
    upsert_gaps,
)
from harness_scraper.experience.gate import collect_event_ids
from harness_scraper.experience.labels import PriceCase, compute_labels
from harness_scraper.experience.ledger import load_ledger, to_record, upsert_labels
from harness_scraper.experience.legacy import ImportReport, import_legacy
from harness_scraper.experience.manifest import (
    build_manifest,
    replay_manifest,
    write_manifest,
)
from harness_scraper.experience.metrics import bootstrap_delta, compute_metrics
from harness_scraper.experience.prices import label_pending
from harness_scraper.experience.promotion import PromotionJob, rollback, run_promotion
from harness_scraper.experience.promotions import build_promotion_jobs
from harness_scraper.experience.proposals import PatchArtifact
from harness_scraper.experience.report import ReportIngestResult, ingest_reports
from harness_scraper.experience.runlog import RunMetric, upsert_run_metric
from harness_scraper.experience.stats import compute_experience, write_experience_stats
from harness_scraper.goal_agent import REPO_SKILL_DIR, GoalAgent
from harness_scraper.tools.fetch_financial_news import FetchFinancialNewsTool

SCRAPER_ROOT = Path(__file__).parents[2]

# Default output directory for One-Pagers
DEFAULT_OUTPUT_DIR = SCRAPER_ROOT / "output"
DEFAULT_SNAPSHOT_DIR = SCRAPER_ROOT / "experience" / "snapshots"
DEFAULT_ONTOLOGY = DEFAULT_BUNDLE_ROOT / "current" / "ontology.yaml"
DEFAULT_RULES = DEFAULT_BUNDLE_ROOT / "current" / "rules.yaml"
DEFAULT_EVENT_LOG = SCRAPER_ROOT / "experience" / "events.jsonl"
DEFAULT_GATE_CONFIG = DEFAULT_BUNDLE_ROOT / "current" / "gate.yaml"
DEFAULT_LEDGER = SCRAPER_ROOT / "experience" / "ledger.jsonl"
DEFAULT_GAPS = SCRAPER_ROOT / "experience" / "gaps.jsonl"
DEFAULT_DASHBOARD = SCRAPER_ROOT / "experience" / "DASHBOARD.md"
DEFAULT_PROMOTIONS = SCRAPER_ROOT / "experience" / "promotions"
DEFAULT_STATS = SCRAPER_ROOT / "experience" / "stats.json"
DEFAULT_LEGACY_LEDGER = SCRAPER_ROOT / "experience" / "legacy_ledger.jsonl"
DEFAULT_PRIORS = SCRAPER_ROOT / "experience" / "legacy_priors.json"
DEFAULT_REPORT_LEDGER = SCRAPER_ROOT / "experience" / "run_goal_ledger.jsonl"
DEFAULT_REPORT_EVENTS = SCRAPER_ROOT / "experience" / "report_events"
DEFAULT_FIXTURES = SCRAPER_ROOT / "eval" / "fixtures.jsonl"
DEFAULT_EVAL_BASELINE = SCRAPER_ROOT / "eval" / "baseline.json"
DEFAULT_MANIFEST = SCRAPER_ROOT / "experience" / "manifest.json"
DEFAULT_RUN_METRICS = SCRAPER_ROOT / "experience" / "run_metrics.jsonl"
DEFAULT_CONSISTENCY = SCRAPER_ROOT / "experience" / "consistency.json"
DEFAULT_CONSISTENCY_OUTPUTS = SCRAPER_ROOT / "experience" / "consistency_outputs.json"
DEFAULT_AI_TRENDS_ONTOLOGY = SCRAPER_ROOT / "ontology" / "ai_trends.yaml"
DEFAULT_AI_TRENDS = SCRAPER_ROOT / "experience" / "AI_TRENDS.md"
DEFAULT_AI_TRENDS_STATS = SCRAPER_ROOT / "experience" / "ai_trend_stats.json"


def _resolved_assets(args) -> tuple[str, str, str]:
    root = getattr(args, "bundle_root", None)
    if root:
        ontology, rules, config = current_assets(Path(root))
        return str(ontology), str(rules), str(config)
    return (
        getattr(args, "ontology", None) or str(DEFAULT_ONTOLOGY),
        getattr(args, "rules", None) or str(DEFAULT_RULES),
        getattr(args, "config", None) or str(DEFAULT_GATE_CONFIG),
    )


def setup_logging(verbose: bool = False):
    """Configure logging"""
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%H:%M:%S",
    )


def cmd_goal(args):
    """Run goal-driven extraction (autonomous until goal achieved)"""
    setup_logging(args.verbose)
    config = load_config()

    # Ensure output directory exists
    output_dir = DEFAULT_OUTPUT_DIR
    output_dir.mkdir(parents=True, exist_ok=True)

    agent = GoalAgent(
        config=config,
        skill=args.skill,
        memory_path=output_dir / "MEMORY.md",
    )

    # Build goal from args or skill
    if args.goal:
        goal = args.goal
    else:
        # Default goals based on skill
        if args.skill == "hk-stocks-alpha":
            goal = "提取港股市场信号：识别 3 个以上左侧交易机会（回购潮、政策事件）"
        elif args.skill:
            goal = f"根据技能 {args.skill} 提取高价值信息，生成 One-Pager"
        else:
            goal = "提取 AI 行业情报：识别 3 个以上新范式项目，保存 One-Pager"

    print(f"\n🎯 Goal: {goal}\n")

    result = asyncio.run(agent.run_goal(
        goal=goal,
        max_iterations=args.max_iterations,
        timeout_seconds=args.timeout,
    ))

    print("\n=== Goal Result ===")
    print(f"Status: {result.status}")
    print(f"Iterations: {result.total_iterations}")
    if result.status == GoalStatus.ACHIEVED:
        print("✅ Goal achieved!")
    else:
        print(f"❌ Goal not achieved: {result.status}")
    print(f"\n{result.content}")


def cmd_agent(args):
    """Run one-shot agent (for simple cases)"""
    setup_logging(args.verbose)
    config = load_config()

    # Ensure output directory exists
    output_dir = DEFAULT_OUTPUT_DIR
    output_dir.mkdir(parents=True, exist_ok=True)

    # Tools are now auto-selected from skill's tools.allowed frontmatter
    agent = IntelAgent(
        config=config,
        skill=args.skill,
        memory_path=output_dir / "MEMORY.md",
    )

    # Build prompt
    if args.prompt:
        prompt = args.prompt
    else:
        # Default prompts based on skill
        if args.skill == "hk-stocks-alpha":
            prompt = """运行港股 Alpha 捕获：

1. 使用 fetch_hkex 抓取港交所公告（回购、减持）
2. 使用 fetch_financial_news 获取财经快讯

识别左侧信号（回购潮、政策事件），生成交易快报"""
        elif args.skill:
            prompt = f"""运行情报抽取（技能：{args.skill}）：

根据技能文件定义的工作流程执行，使用技能指定的工具。

识别高价值信息，生成 One-Pager"""
        else:
            # Default: AI intelligence
            prompt = """运行 AI 情报抽取：

1. 使用 fetch_rss 抓取以下 RSS 源：
   - https://openai.com/blog/rss.xml
   - https://huggingface.co/blog/feed.xml

2. 使用 fetch_hn 抓取 Hacker News 高分帖子 (min_points=150)

3. 使用 fetch_show_hn 抓取 Show HN 早期新项目 (min_points=50)

4. 使用 fetch_github_trending 抓取 Python 和 TypeScript trending

识别新范式项目：
- 使用 fetch_url 深度抓取 README
- 使用 save_one_pager 保存情报一页纸"""

    result = asyncio.run(agent.run(prompt=prompt, verbose=args.verbose))
    print("\n=== Agent Result ===")
    print(result.content)


def cmd_gate_event(args):
    """Validate a structured event against frozen snapshots and rules."""
    event_path = Path(args.event)
    ontology, rules, _ = _resolved_assets(args)
    report = validate_event(
        event_path=event_path,
        snapshot_dir=Path(args.snapshots),
        ontology_path=Path(ontology),
        rules_path=Path(rules),
        known_event_ids=collect_event_ids(Path(args.events_dir)),
    )

    event_id = ""
    try:
        event_id = json.loads(event_path.read_text(encoding="utf-8")).get("event_id", "")
    except (OSError, UnicodeDecodeError, json.JSONDecodeError, AttributeError):
        event_id = ""
    if event_id and not args.no_log:
        emit_gate_event(report, args.run_id or "manual", event_id, Path(args.log))

    if args.json:
        print(json.dumps(report.model_dump(), sort_keys=True, ensure_ascii=False))
    else:
        print(f"gate: {'PASS' if report.ok else 'REJECT'}")
        for check in report.checks:
            print(f"  {check.id}: {'ok' if check.passed else check.detail}")
        for error in report.errors:
            print(f"  error: {error}")
        for warning in report.warnings:
            print(f"  warning: {warning}")
    return 0 if report.ok else 1


def cmd_compute_labels(args):
    """Compute deterministic labels from frozen price cases."""
    data = json.loads(Path(args.cases).read_text(encoding="utf-8"))
    raw_cases = data if isinstance(data, list) else [data]
    cases = [PriceCase.model_validate(item) for item in raw_cases]
    _, _, config_path = _resolved_assets(args)
    config = load_gate_config(Path(config_path))
    results = compute_labels(cases, config)
    payload = [item.model_dump(mode="json") for item in results]
    print(json.dumps(payload, sort_keys=True, ensure_ascii=False))
    return 0


def cmd_ledger_apply(args):
    """Compute labels and upsert them into the experience ledger."""
    data = json.loads(Path(args.cases).read_text(encoding="utf-8"))
    raw_cases = data if isinstance(data, list) else [data]
    cases = [PriceCase.model_validate(item) for item in raw_cases]
    _, _, config_path = _resolved_assets(args)
    config = load_gate_config(Path(config_path))
    labels = compute_labels(cases, config)
    records = upsert_labels(
        Path(args.ledger),
        [to_record(case, label) for case, label in zip(cases, labels, strict=True)],
    )
    print(json.dumps({"ledger_records": len(records)}, sort_keys=True, ensure_ascii=False))
    return 0


def cmd_experience_report(args):
    """Report metrics from the ledger; the final audit set is report-only."""
    _, _, config_path = _resolved_assets(args)
    config = load_gate_config(Path(config_path))
    consistency = args.consistency
    if consistency is None and args.consistency_file:
        consistency = float(
            json.loads(Path(args.consistency_file).read_text(encoding="utf-8"))["S"]
        )
    records = load_ledger(Path(args.ledger))
    candidates = None
    if args.candidates:
        candidates = len(json.loads(Path(args.candidates).read_text(encoding="utf-8")))

    samples = [
        EvalSample(item.event_id, item.as_of, item.signal, item.source_grade) for item in records
    ]
    split = split_eval_sets(samples, config)
    audit_ids = set(split.audit_ids)
    audit_records = [item for item in records if item.event_id in audit_ids]
    reported = [item for item in records if item.event_id not in audit_ids]

    baseline = load_ledger(Path(args.baseline)) if args.baseline else None
    report = asdict(
        compute_metrics(
            reported,
            config,
            candidates=candidates,
            consistency=consistency,
            baseline_records=baseline,
        )
    )
    report["audit"] = {
        "event_ids": sorted(split.audit_ids),
        "metrics": asdict(compute_metrics(audit_records, config, candidates=len(audit_records))),
    }
    if consistency is not None and baseline:
        baseline_consistency = args.baseline_consistency
        if baseline_consistency is None:
            baseline_consistency = consistency
        ci = bootstrap_delta(
            reported,
            baseline,
            config,
            consistency,
            baseline_consistency,
        )
        report["delta_ci"] = asdict(ci)
    print(json.dumps(report, sort_keys=True, ensure_ascii=False))
    return 0


def cmd_propose(args):
    """Ask the configured proposer model for an asset patch."""
    ontology, rules, config_path = _resolved_assets(args)
    gaps = [item for item in load_gaps(Path(args.gaps)) if item.gap_id == args.gap_id]
    if not gaps:
        print(json.dumps({"error": "gap_not_found"}, sort_keys=True))
        return 1
    config = load_gate_config(Path(config_path))
    patch = asyncio.run(
        propose_patch_with_llm(gaps[0], Path(ontology), Path(rules), Path(config_path), config)
    )
    output = Path(args.out)
    output.mkdir(parents=True, exist_ok=True)
    for name, text in (
        ("ontology.yaml", patch.ontology_text),
        ("rules.yaml", patch.rules_text),
        ("gate.yaml", patch.config_text),
    ):
        (output / name).write_text(text, encoding="utf-8")
    print(json.dumps({"patch_id": patch.patch_id, "gap_id": patch.gap_id}, sort_keys=True))
    return 0


def cmd_review(args):
    """Ask the configured reviewer model to adjudicate a patch."""
    _, _, config_path = _resolved_assets(args)
    config = load_gate_config(Path(config_path))
    patch_dir = Path(args.patch_dir)
    patch = PatchArtifact(
        patch_id=args.patch_id,
        gap_id=args.gap_id,
        ontology_text=(patch_dir / "ontology.yaml").read_text(encoding="utf-8"),
        rules_text=(patch_dir / "rules.yaml").read_text(encoding="utf-8"),
        config_text=(patch_dir / "gate.yaml").read_text(encoding="utf-8"),
    )
    verdict = asyncio.run(review_patch_with_llm(patch, config))
    Path(args.out).write_text(verdict.model_dump_json(), encoding="utf-8")
    print(json.dumps(verdict.model_dump(mode="json"), sort_keys=True, ensure_ascii=False))
    return 0


async def _fetch_news(keywords: list[str], limit: int) -> str:
    context = ToolContext(
        session_id="extract",
        working_directory=Path.cwd(),
        permissions=PermissionSet.full_access(),
    )
    result = await FetchFinancialNewsTool().execute(
        {"source": "cailian", "keywords": keywords, "limit": limit}, context
    )
    if not result.success:
        raise RuntimeError(result.error or "news_fetch_failed")
    return result.content


def cmd_extract(args):
    """Extract structured events from today's news into the gate pipeline."""
    day = date.fromisoformat(args.date) if args.date else date.today()
    raw = (
        Path(args.raw).read_text(encoding="utf-8")
        if args.raw
        else asyncio.run(_fetch_news(args.keywords, args.limit))
    )
    model = args.model or os.environ.get("HARNESS_LLM_MODEL") or "opencode-go/hy4-flash"
    report = asyncio.run(
        extract_events(
            raw_text=raw,
            source_url=args.source_url,
            day=day,
            ontology_path=Path(args.ontology),
            rules_path=Path(args.rules),
            snapshot_dir=Path(args.snapshots),
            output_dir=Path(args.output_dir),
            model_identifier=model,
            max_events=args.max_events,
            gaps_path=Path(args.gaps),
        )
    )
    manifest = build_manifest(
        run_id=f"extract-{day.isoformat()}",
        model=model,
        snapshot_dir=Path(args.snapshots),
        event_paths=report.written,
        ontology_path=Path(args.ontology),
        rules_path=Path(args.rules),
        config_path=Path(args.config),
    )
    write_manifest(Path(args.manifest), manifest)
    upsert_run_metric(
        Path(args.metrics),
        RunMetric(
            run_id=f"extract-{day.isoformat()}",
            stage="extract",
            date=day.isoformat(),
            candidates=report.candidates,
            accepted=report.accepted,
            rejected=report.rejected,
            errors=report.errors,
        ),
    )
    print(json.dumps(asdict(report), sort_keys=True, ensure_ascii=False))
    return 0


def cmd_report_ingest(args):
    """Ingest alphaN reports produced by run_goal into the isolated ledger."""
    ontology, rules, config_path = _resolved_assets(args)
    today = date.fromisoformat(args.today) if args.today else date.today()
    snapshots = args.snapshots or os.environ.get("HARNESS_SNAPSHOT_DIR")
    if not snapshots:
        print(json.dumps({"error": "snapshot_dir_missing"}, sort_keys=True))
        return 1
    model = args.model or os.environ.get("HARNESS_LLM_MODEL") or "opencode-go/hy4-flash"
    report: ReportIngestResult = asyncio.run(
        ingest_reports(
            reports_dir=Path(args.reports_dir),
            snapshots_dir=Path(snapshots),
            config_path=Path(config_path),
            ontology_path=Path(ontology),
            rules_path=Path(rules),
            events_dir=Path(args.events_dir),
            ledger_path=Path(args.ledger),
            gaps_path=Path(args.gaps) if args.gaps else None,
            model_identifier=model,
            today=today,
            max_reports=args.max_reports,
        )
    )
    manifest = build_manifest(
        run_id=f"report-{today.isoformat()}",
        model=model,
        snapshot_dir=Path(snapshots),
        event_paths=report.written,
        ontology_path=Path(ontology),
        rules_path=Path(rules),
        config_path=Path(config_path),
    )
    write_manifest(Path(args.manifest), manifest)
    upsert_run_metric(
        Path(args.metrics),
        RunMetric(
            run_id=f"report-{today.isoformat()}",
            stage="report-ingest",
            date=today.isoformat(),
            candidates=report.candidates,
            accepted=report.accepted,
            rejected=report.rejected,
            labeled=report.labeled,
            errors=report.errors,
        ),
    )
    print(json.dumps(asdict(report), sort_keys=True, ensure_ascii=False))
    return 0


def cmd_eval_fixtures(args):
    """Evaluate golden/negative fixtures and optionally write baseline."""
    ontology, rules, config_path = _resolved_assets(args)
    fixtures = Path(args.fixtures)
    report = evaluate_fixtures(
        fixtures, Path(ontology), Path(rules), Path(config_path)
    )
    if args.write_baseline:
        write_fixture_baseline(Path(args.baseline), fixtures, report)
    summary = {
        "fixtures": len(report.cases),
        "passed": report.passed,
        "failed": report.failed,
        "all_matched": report.all_matched,
        "records": len(report.records),
        "mismatches": sorted(
            case.fixture_id for case in report.cases if not case.matched
        ),
    }
    print(json.dumps(summary, sort_keys=True, ensure_ascii=False))
    return 0 if report.all_matched else 1


def cmd_replay(args):
    """Replay deterministic gate checks recorded in a frozen manifest."""
    result = replay_manifest(Path(args.manifest))
    print(json.dumps(result, sort_keys=True, ensure_ascii=False))
    return 0 if result["ok"] else 1


def cmd_rollback(args):
    """Switch the asset bundle current pointer back to a previous version."""
    try:
        rollback(Path(args.bundle_root), args.version)
    except ValueError as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, sort_keys=True))
        return 1
    print(json.dumps({"ok": True, "version": args.version}, sort_keys=True))
    return 0


def cmd_import_legacy(args):
    """Mine priors from historical reports and rebuild labels from real prices."""
    ontology, rules, config_path = _resolved_assets(args)
    today = date.fromisoformat(args.today) if args.today else date.today()
    report: ImportReport = import_legacy(
        reports_dir=Path(args.reports_dir),
        config_path=Path(config_path),
        ontology_path=Path(ontology),
        rules_path=Path(rules),
        ledger_path=Path(args.legacy_ledger),
        priors_path=Path(args.priors),
        today=today,
        merge=not args.no_merge,
    )
    config = load_gate_config(Path(config_path))
    records = load_ledger(Path(args.ledger)) + load_ledger(Path(args.legacy_ledger))
    write_experience_stats(Path(args.stats), compute_experience(records, config))
    print(json.dumps(asdict(report), sort_keys=True, ensure_ascii=False))
    return 0


def cmd_refresh_experience(args):
    """Recompute experience statistics from the ledger without labeling."""
    _, _, config_path = _resolved_assets(args)
    config = load_gate_config(Path(config_path))
    records = load_ledger(Path(args.ledger)) + load_ledger(Path(args.legacy_ledger))
    report = compute_experience(records, config)
    write_experience_stats(Path(args.stats), report)
    print(json.dumps({"signals": len(report.signals)}, sort_keys=True))
    return 0


def _record_promotion_error(gaps_path: Path, event_id: str, detail: str) -> None:
    digest = hashlib.sha256(f"{event_id}|{detail}".encode()).hexdigest()[:12]
    upsert_gaps(
        gaps_path,
        [
            GapRecord(
                gap_id=f"promote-{digest}",
                gap_type="promotion_error",
                event_id=event_id,
                target_signal="",
                detail=detail,
                status="rejected",
            )
        ],
    )


def _load_flywheel_jobs(promotions_dir: Path) -> list[FlywheelJob]:
    jobs: list[FlywheelJob] = []
    for job_path in sorted(promotions_dir.glob("*/*/job.json")):
        try:
            jobs.append(
                FlywheelJob.model_validate(
                    json.loads(job_path.read_text(encoding="utf-8"))
                )
            )
        except (OSError, ValueError, UnicodeDecodeError):
            continue
    return jobs


def cmd_label_pending(args):
    """Backfill T+10 labels, refresh experience stats and draft promotion jobs."""
    ontology, rules, config_path = _resolved_assets(args)
    today = date.fromisoformat(args.today) if args.today else date.today()
    ledger = Path(args.ledger)
    before = load_ledger(ledger)
    report = label_pending(
        events_dir=Path(args.events_dir),
        ledger_path=ledger,
        config_path=Path(config_path),
        today=today,
        report_events_dir=Path(args.report_events),
    )
    after = load_ledger(ledger)
    config = load_gate_config(Path(config_path))
    legacy = load_ledger(Path(args.legacy_ledger))
    write_experience_stats(Path(args.stats), compute_experience(after + legacy, config))
    gaps_path = Path(args.gaps)
    promotions_dir = Path(args.promotions)
    open_gaps = [item for item in load_gaps(gaps_path) if item.status == "open"]
    open_gap_ids = {item.gap_id for item in open_gaps}
    new_events = set(report.written)
    auto_work = bool(args.auto_promote) and (
        any(item.event_id in new_events for item in open_gaps)
        or any(
            job.gap_id in open_gap_ids
            for job in _load_flywheel_jobs(promotions_dir)
        )
    )
    consistency = args.consistency
    if consistency is None and args.consistency_file:
        consistency = float(
            json.loads(Path(args.consistency_file).read_text(encoding="utf-8"))["S"]
        )
    if consistency is None and auto_work:
        try:
            result = asyncio.run(
                run_consistency(
                    fixtures_path=Path(args.fixtures),
                    ontology_path=Path(ontology),
                    rules_path=Path(rules),
                    config_path=Path(config_path),
                    outputs_path=DEFAULT_CONSISTENCY_OUTPUTS,
                    report_path=DEFAULT_CONSISTENCY,
                )
            )
            consistency = float(result["S"])
        except Exception:
            consistency = 0.0
    if consistency is None:
        if DEFAULT_CONSISTENCY.exists():
            consistency = float(
                json.loads(DEFAULT_CONSISTENCY.read_text(encoding="utf-8"))["S"]
            )
        else:
            consistency = 0.0
    drafts = build_promotion_jobs(
        before=before,
        after=after,
        new_ids=report.written,
        gaps_path=gaps_path,
        events_dir=Path(args.events_dir),
        promotions_dir=promotions_dir,
        config_path=Path(config_path),
        ontology_path=Path(ontology),
        rules_path=Path(rules),
        fixtures_path=Path(args.fixtures),
        bundle_root=Path(args.bundle_root) if args.bundle_root else DEFAULT_BUNDLE_ROOT,
        snapshots_dir=Path(args.snapshots),
        today=today,
        consistency=consistency,
    )
    payload = asdict(report)
    payload["promotion_drafts"] = len(drafts.jobs)
    promotions: list[dict] = []
    if args.auto_promote:
        draft_paths = {str(path) for path in drafts.jobs}
        open_gap_ids = {item.gap_id for item in load_gaps(gaps_path) if item.status == "open"}
        candidates = list(drafts.jobs) + sorted(
            promotions_dir.glob("*/*/job.json"), reverse=True
        )
        seen_paths: set[str] = set()
        seen_gaps: set[str] = set()
        for job_path in candidates:
            path_key = str(job_path)
            if path_key in seen_paths:
                continue
            try:
                job = FlywheelJob.model_validate(
                    json.loads(job_path.read_text(encoding="utf-8"))
                )
            except (OSError, ValueError, UnicodeDecodeError):
                continue
            if path_key not in draft_paths and job.gap_id not in open_gap_ids:
                continue
            if job.gap_id in seen_gaps:
                continue
            seen_paths.add(path_key)
            seen_gaps.add(job.gap_id)
            try:
                outcome = run_flywheel(job, apply=True)
            except Exception as exc:
                detail = f"{type(exc).__name__}: {exc}"[:200]
                record_gap_failure(gaps_path, job.gap_id, detail)
                _record_promotion_error(gaps_path, job.gap_id, detail)
                promotions.append({"job": path_key, "ok": False, "error": detail})
                continue
            promotion = {
                "job": path_key,
                "ok": outcome.ok,
                "version": outcome.version,
                "errors": outcome.errors,
            }
            if outcome.ok and outcome.version is not None:
                mark_gap_resolved(gaps_path, job.gap_id, outcome.version)
            else:
                detail = ",".join(outcome.errors) or outcome.audit_health
                record_gap_failure(gaps_path, job.gap_id, detail)
                _record_promotion_error(gaps_path, job.gap_id, detail)
            promotions.append(promotion)
    payload["promotions"] = promotions
    upsert_run_metric(
        Path(args.metrics),
        RunMetric(
            run_id=f"label-{today.isoformat()}",
            stage="label-pending",
            date=today.isoformat(),
            labeled=report.labeled,
            scanned=report.scanned,
            failed=report.failed,
            promotion_drafts=len(drafts.jobs),
            promotions_ok=sum(1 for item in promotions if item.get("ok")),
            promotions_failed=sum(1 for item in promotions if not item.get("ok")),
            errors=report.errors,
        ),
    )
    print(json.dumps(payload, sort_keys=True, ensure_ascii=False))
    return 0


def cmd_ai_trends(args):
    """Aggregate AI reports against trend ontology and write trend experience."""
    as_of = date.fromisoformat(args.today) if args.today else date.today()
    report = analyze_ai_trends(
        Path(args.ontology),
        Path(args.reports_dir),
        as_of,
        window_days=args.window_days,
        previous_days=args.previous_days,
    )
    write_ai_trend_report(report, Path(args.out), Path(args.stats))
    print(
        json.dumps(
            {
                "as_of": report["as_of"],
                "counts": report["counts"],
                "top_trends": [
                    {
                        "name": row["name"],
                        "state": state_label(row["state"]),
                        "current_reports": row["current_reports"],
                        "previous_reports": row["previous_reports"],
                    }
                    for row in report["trends"][:5]
                ],
                "markdown": str(args.out),
                "stats": str(args.stats),
            },
            ensure_ascii=False,
            sort_keys=True,
        )
    )
    return 0


def cmd_dashboard(args):
    """Render a read-only Markdown dashboard from experience artifacts."""
    _, _, config_path = _resolved_assets(args)
    markdown = render_dashboard(
        ledger_path=Path(args.ledger),
        config_path=Path(config_path),
        consistency_path=Path(args.consistency) if args.consistency else None,
        gate_log_path=Path(args.gate_log) if args.gate_log else None,
        gaps_path=Path(args.gaps) if args.gaps else None,
        bundle_root=Path(args.bundle_root) if args.bundle_root else None,
        stats_path=Path(args.stats) if args.stats else None,
        metrics_path=Path(args.metrics) if args.metrics else None,
    )
    output = Path(args.out)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(markdown, encoding="utf-8")
    print(json.dumps({"dashboard": str(output)}, sort_keys=True, ensure_ascii=False))
    return 0


def cmd_acceptance(args):
    """Print acceptance summary from recent run metrics, stats and gaps."""
    summary = summarize_acceptance(
        Path(args.metrics),
        Path(args.stats) if args.stats else None,
        Path(args.gaps) if args.gaps else None,
    )
    print(json.dumps(summary, sort_keys=True, ensure_ascii=False))
    return 0 if summary["ok"] else 1


async def _run_consistency_command(args):
    ontology, rules, config_path = _resolved_assets(args)
    return await run_consistency(
        fixtures_path=Path(args.fixtures),
        ontology_path=Path(ontology),
        rules_path=Path(rules),
        config_path=Path(config_path),
        outputs_path=Path(args.outputs),
        report_path=Path(args.out),
    )


def cmd_consistency_run(args):
    """Run the fixed three-model consistency sample set and write S artifacts."""
    payload = asyncio.run(_run_consistency_command(args))
    print(json.dumps(payload, sort_keys=True, ensure_ascii=False))
    return 0


def cmd_consistency(args):
    """Compute cross-model structured consistency from model output artifacts."""
    outputs = [
        ModelOutput.model_validate(item)
        for item in json.loads(Path(args.outputs).read_text(encoding="utf-8"))
    ]
    _, _, config_path = _resolved_assets(args)
    config_path = Path(config_path)
    report = compute_consistency(outputs, load_gate_config(config_path))
    payload = asdict(report)
    if args.out:
        Path(args.out).write_text(
            json.dumps(payload, sort_keys=True, ensure_ascii=False), encoding="utf-8"
        )
    print(json.dumps(payload, sort_keys=True, ensure_ascii=False))
    return 0


def cmd_capture_gaps(args):
    """Turn deterministic gate rejections into gap-pool records."""
    ontology, rules, _ = _resolved_assets(args)
    report = validate_event(
        Path(args.event),
        Path(args.snapshots),
        Path(ontology),
        Path(rules),
        collect_event_ids(Path(args.events_dir)),
    )
    gaps = capture_gaps(Path(args.event), report, Path(args.gaps))
    print(
        json.dumps(
            {
                "gate_ok": report.ok,
                "captured": len(gaps),
                "gap_ids": [item.gap_id for item in gaps],
            },
            sort_keys=True,
            ensure_ascii=False,
        )
    )
    return 0


def cmd_flywheel(args):
    """Run propose → review → promotion adjudication in one step."""
    job = FlywheelJob.model_validate(json.loads(Path(args.job).read_text(encoding="utf-8")))
    report = run_flywheel(job, apply=args.apply)
    print(json.dumps(asdict(report), sort_keys=True, ensure_ascii=False))
    return 0 if report.ok else 1


def cmd_promote(args):
    """Adjudicate a promotion job and optionally switch the version bundle."""
    job = PromotionJob.model_validate(json.loads(Path(args.job).read_text(encoding="utf-8")))
    report = run_promotion(job, apply=args.apply)
    print(json.dumps(asdict(report), sort_keys=True, ensure_ascii=False))
    return 0 if report.ok else 1


def cmd_config(args):
    """Manage config"""
    if args.show:
        config = load_config()
        print(f"LLM: {config.llm.provider} @ {config.llm.base_url}")
        print(f"Model: {config.llm.model}")
        print(f"Output: {config.output.directory}")
        print(f"RSS sources: {len(config.sources.rss)}")
    else:
        path = create_default_config_file()
        print(f"Created config file: {path}")
        print("Edit it to add your API key and customize sources.")


def cmd_skills(args):
    """List available skills"""
    skill_dir = REPO_SKILL_DIR
    if not skill_dir.exists():
        print(f"Skill directory not found: {skill_dir}")
        print(f"Create skill files in {skill_dir} directory.")
        return

    skill_files = list(skill_dir.glob("*.md"))
    if not skill_files:
        print(f"No skill files found in {skill_dir}")
        print("\nExample skills:")
        print("  - ai-intelligence.md  # AI intelligence extraction")
        print("  - hk-stocks-alpha.md   # HK stock analysis")
        return

    print(f"Available skills in {skill_dir}:\n")
    for skill_file in sorted(skill_files):
        skill_name = skill_file.stem
        print(f"  --skill {skill_name}")

    print("\nUsage:")
    print(f"  harness-scraper --skill {skill_files[0].stem}")


def main():
    parser = argparse.ArgumentParser(
        prog="harness-scraper",
        description="AI Intelligence Extraction System (Goal-Driven)",
    )
    parser.add_argument("-v", "--verbose", action="store_true", help="Verbose output")
    parser.add_argument(
        "--skill",
        type=str,
        default=None,
        help="Skill to load (e.g., ai-intelligence, hk-stocks-alpha)",
    )

    subparsers = parser.add_subparsers(dest="command", help="Commands")

    # goal command (default, goal-driven execution)
    goal_parser = subparsers.add_parser("goal", help="Goal-driven extraction (autonomous)")
    goal_parser.add_argument("goal", nargs="?", help="Goal description")
    goal_parser.add_argument("--max-iterations", type=int, default=20, help="Max iterations")
    goal_parser.add_argument("--timeout", type=int, default=1800, help="Timeout seconds")
    goal_parser.set_defaults(func=cmd_goal)

    # agent command (one-shot execution)
    agent_parser = subparsers.add_parser("agent", help="One-shot agent execution")
    agent_parser.add_argument("prompt", nargs="?", help="Custom prompt")
    agent_parser.set_defaults(func=cmd_agent)

    # gate-event command
    gate_parser = subparsers.add_parser("gate-event", help="Validate a structured event")
    gate_parser.add_argument("event", help="Path to the event JSON file")
    gate_parser.add_argument(
        "--snapshots", default=str(DEFAULT_SNAPSHOT_DIR), help="Frozen snapshot directory"
    )
    gate_parser.add_argument("--ontology", default=str(DEFAULT_ONTOLOGY), help="Ontology YAML path")
    gate_parser.add_argument("--rules", default=str(DEFAULT_RULES), help="Rules YAML path")
    gate_parser.add_argument(
        "--events-dir", default=str(DEFAULT_OUTPUT_DIR), help="Accepted event directory for links"
    )
    gate_parser.add_argument("--run-id", default=None, help="Run ID written to structured log")
    gate_parser.add_argument(
        "--log", default=str(DEFAULT_EVENT_LOG), help="Structured event log path"
    )
    gate_parser.add_argument("--no-log", action="store_true", help="Do not append to the event log")
    gate_parser.add_argument("--json", action="store_true", help="Print machine-readable report")
    gate_parser.add_argument("--bundle-root", default=None, help="Pinned version bundle root")
    gate_parser.set_defaults(func=cmd_gate_event)

    # compute-labels command
    labels_parser = subparsers.add_parser("compute-labels", help="Compute frozen labels")
    labels_parser.add_argument("cases", help="Path to a price case JSON or list")
    labels_parser.add_argument(
        "--config", default=str(DEFAULT_GATE_CONFIG), help="Frozen gate config"
    )
    labels_parser.add_argument("--bundle-root", default=None, help="Pinned version bundle root")
    labels_parser.set_defaults(func=cmd_compute_labels)

    # ledger-apply command
    ledger_parser = subparsers.add_parser("ledger-apply", help="Upsert labels into ledger")
    ledger_parser.add_argument("cases", help="Path to a price case JSON or list")
    ledger_parser.add_argument("--ledger", default=str(DEFAULT_LEDGER), help="Ledger JSONL path")
    ledger_parser.add_argument(
        "--config", default=str(DEFAULT_GATE_CONFIG), help="Frozen gate config"
    )
    ledger_parser.add_argument("--bundle-root", default=None, help="Pinned version bundle root")
    ledger_parser.set_defaults(func=cmd_ledger_apply)

    # experience-report command
    report_parser = subparsers.add_parser("experience-report", help="Report experience metrics")
    report_parser.add_argument("--ledger", default=str(DEFAULT_LEDGER), help="Ledger JSONL path")
    report_parser.add_argument("--candidates", default=None, help="Candidate event ID list JSON")
    report_parser.add_argument("--baseline", default=None, help="Baseline ledger JSONL path")
    report_parser.add_argument(
        "--consistency", type=float, default=None, help="Cross-model S value"
    )
    report_parser.add_argument("--baseline-consistency", type=float, default=None)
    report_parser.add_argument("--consistency-file", default=None, help="Consistency report JSON")
    report_parser.add_argument(
        "--config", default=str(DEFAULT_GATE_CONFIG), help="Frozen gate config"
    )
    report_parser.add_argument("--bundle-root", default=None, help="Pinned version bundle root")
    report_parser.set_defaults(func=cmd_experience_report)

    # propose command
    propose_parser = subparsers.add_parser("propose", help="Ask LLM for an asset patch")
    propose_parser.add_argument("gap_id", help="Gap ID from the gap pool")
    propose_parser.add_argument("--gaps", default=str(DEFAULT_GAPS), help="Gap pool JSONL path")
    propose_parser.add_argument("--out", required=True, help="Patch output directory")
    propose_parser.add_argument("--ontology", default=str(DEFAULT_ONTOLOGY))
    propose_parser.add_argument("--rules", default=str(DEFAULT_RULES))
    propose_parser.add_argument("--config", default=str(DEFAULT_GATE_CONFIG))
    propose_parser.add_argument("--bundle-root", default=None, help="Pinned version bundle root")
    propose_parser.set_defaults(func=cmd_propose)

    # review command
    review_parser = subparsers.add_parser("review", help="Ask reviewer LLM to adjudicate")
    review_parser.add_argument("patch_id", help="Patch ID under review")
    review_parser.add_argument("gap_id", help="Gap ID the patch addresses")
    review_parser.add_argument("--patch-dir", required=True, help="Patch artifact directory")
    review_parser.add_argument("--out", required=True, help="Review verdict JSON path")
    review_parser.add_argument("--config", default=str(DEFAULT_GATE_CONFIG))
    review_parser.add_argument("--bundle-root", default=None, help="Pinned version bundle root")
    review_parser.set_defaults(func=cmd_review)

    # extract command
    extract_parser = subparsers.add_parser("extract", help="Extract events from news")
    extract_parser.add_argument("--raw", default=None, help="Raw news text file (skip fetching)")
    extract_parser.add_argument("--keywords", nargs="*", default=["港股", "回购", "版号"])
    extract_parser.add_argument("--limit", type=int, default=30)
    extract_parser.add_argument("--source-url", default="https://www.cls.cn")
    extract_parser.add_argument("--date", default=None, help="ISO date (default: today)")
    extract_parser.add_argument("--snapshots", default=str(DEFAULT_SNAPSHOT_DIR))
    extract_parser.add_argument("--output-dir", default=str(DEFAULT_OUTPUT_DIR))
    extract_parser.add_argument("--ontology", default=str(DEFAULT_ONTOLOGY))
    extract_parser.add_argument("--rules", default=str(DEFAULT_RULES))
    extract_parser.add_argument("--config", default=str(DEFAULT_GATE_CONFIG))
    extract_parser.add_argument("--manifest", default=str(DEFAULT_MANIFEST))
    extract_parser.add_argument("--metrics", default=str(DEFAULT_RUN_METRICS))
    extract_parser.add_argument(
        "--model", default=None, help="Proposer model (default: HARNESS_LLM_MODEL)"
    )
    extract_parser.add_argument("--max-events", type=int, default=5)
    extract_parser.add_argument("--gaps", default=str(DEFAULT_GAPS), help="Gap pool JSONL path")
    extract_parser.set_defaults(func=cmd_extract)

    # label-pending command
    label_parser = subparsers.add_parser("label-pending", help="Backfill closed-window labels")
    label_parser.add_argument("--events-dir", default=str(DEFAULT_OUTPUT_DIR))
    label_parser.add_argument("--ledger", default=str(DEFAULT_LEDGER))
    label_parser.add_argument("--report-events", default=str(DEFAULT_REPORT_EVENTS))
    label_parser.add_argument("--legacy-ledger", default=str(DEFAULT_LEGACY_LEDGER))
    label_parser.add_argument("--today", default=None, help="ISO date (default: today)")
    label_parser.add_argument("--bundle-root", default=None)
    label_parser.add_argument("--gaps", default=str(DEFAULT_GAPS))
    label_parser.add_argument("--snapshots", default=str(DEFAULT_SNAPSHOT_DIR))
    label_parser.add_argument("--promotions", default=str(DEFAULT_PROMOTIONS))
    label_parser.add_argument("--stats", default=str(DEFAULT_STATS))
    label_parser.add_argument(
        "--auto-promote", action="store_true", help="Run flywheel immediately on drafts"
    )
    label_parser.add_argument("--config", default=str(DEFAULT_GATE_CONFIG))
    label_parser.add_argument("--fixtures", default=str(DEFAULT_FIXTURES))
    label_parser.add_argument("--metrics", default=str(DEFAULT_RUN_METRICS))
    label_parser.add_argument("--consistency", type=float, default=None)
    label_parser.add_argument("--consistency-file", default=None)
    label_parser.set_defaults(func=cmd_label_pending)

    # report-ingest command
    report_parser = subparsers.add_parser("report-ingest", help="Ingest run_goal alphaN reports")
    report_parser.add_argument("--reports-dir", default=str(DEFAULT_OUTPUT_DIR))
    report_parser.add_argument("--snapshots", default=None, help="Tool snapshot directory")
    report_parser.add_argument("--events-dir", default=str(DEFAULT_REPORT_EVENTS))
    report_parser.add_argument("--ledger", default=str(DEFAULT_REPORT_LEDGER))
    report_parser.add_argument("--gaps", default=str(DEFAULT_GAPS))
    report_parser.add_argument("--today", default=None, help="ISO date (default: today)")
    report_parser.add_argument("--model", default=None)
    report_parser.add_argument("--max-reports", type=int, default=5)
    report_parser.add_argument("--bundle-root", default=None)
    report_parser.add_argument("--config", default=str(DEFAULT_GATE_CONFIG))
    report_parser.add_argument("--manifest", default=str(DEFAULT_MANIFEST))
    report_parser.add_argument("--metrics", default=str(DEFAULT_RUN_METRICS))
    report_parser.set_defaults(func=cmd_report_ingest)

    # eval-fixtures command
    fixtures_parser = subparsers.add_parser("eval-fixtures", help="Evaluate frozen fixtures")
    fixtures_parser.add_argument("--fixtures", default=str(DEFAULT_FIXTURES))
    fixtures_parser.add_argument("--baseline", default=str(DEFAULT_EVAL_BASELINE))
    fixtures_parser.add_argument("--write-baseline", action="store_true")
    fixtures_parser.add_argument("--bundle-root", default=None)
    fixtures_parser.add_argument("--config", default=str(DEFAULT_GATE_CONFIG))
    fixtures_parser.set_defaults(func=cmd_eval_fixtures)

    # replay command
    replay_parser = subparsers.add_parser("replay", help="Replay gate from a frozen manifest")
    replay_parser.add_argument("--manifest", default=str(DEFAULT_MANIFEST))
    replay_parser.set_defaults(func=cmd_replay)

    # import-legacy command
    legacy_parser = subparsers.add_parser("import-legacy", help="Import priors and legacy labels")
    legacy_parser.add_argument("--reports-dir", default=str(DEFAULT_OUTPUT_DIR))
    legacy_parser.add_argument("--priors", default=str(DEFAULT_PRIORS))
    legacy_parser.add_argument("--legacy-ledger", default=str(DEFAULT_LEGACY_LEDGER))
    legacy_parser.add_argument("--ledger", default=str(DEFAULT_LEDGER))
    legacy_parser.add_argument("--stats", default=str(DEFAULT_STATS))
    legacy_parser.add_argument("--today", default=None, help="ISO date (default: today)")
    legacy_parser.add_argument(
        "--no-merge", action="store_true", help="Do not merge priors into assets"
    )
    legacy_parser.add_argument("--bundle-root", default=None)
    legacy_parser.add_argument("--config", default=str(DEFAULT_GATE_CONFIG))
    legacy_parser.set_defaults(func=cmd_import_legacy)

    # refresh-experience command
    experience_parser = subparsers.add_parser("refresh-experience", help="Refresh experience stats")
    experience_parser.add_argument("--ledger", default=str(DEFAULT_LEDGER))
    experience_parser.add_argument("--legacy-ledger", default=str(DEFAULT_LEGACY_LEDGER))
    experience_parser.add_argument("--stats", default=str(DEFAULT_STATS))
    experience_parser.add_argument("--config", default=str(DEFAULT_GATE_CONFIG))
    experience_parser.add_argument("--bundle-root", default=None)
    experience_parser.set_defaults(func=cmd_refresh_experience)

    # dashboard command
    ai_trends_parser = subparsers.add_parser(
        "ai-trends", help="Aggregate AI reports into trend experience"
    )
    ai_trends_parser.add_argument("--reports-dir", default=str(DEFAULT_OUTPUT_DIR))
    ai_trends_parser.add_argument("--ontology", default=str(DEFAULT_AI_TRENDS_ONTOLOGY))
    ai_trends_parser.add_argument("--today", default=None, help="ISO date (default: today)")
    ai_trends_parser.add_argument("--window-days", type=int, default=None)
    ai_trends_parser.add_argument("--previous-days", type=int, default=None)
    ai_trends_parser.add_argument("--out", default=str(DEFAULT_AI_TRENDS))
    ai_trends_parser.add_argument("--stats", default=str(DEFAULT_AI_TRENDS_STATS))
    ai_trends_parser.set_defaults(func=cmd_ai_trends)

    dashboard_parser = subparsers.add_parser("dashboard", help="Render Markdown dashboard")
    dashboard_parser.add_argument("--ledger", default=str(DEFAULT_LEDGER))
    dashboard_parser.add_argument("--consistency", default=str(DEFAULT_CONSISTENCY))
    dashboard_parser.add_argument("--gate-log", default=str(DEFAULT_EVENT_LOG))
    dashboard_parser.add_argument("--gaps", default=str(DEFAULT_GAPS))
    dashboard_parser.add_argument("--out", default=str(DEFAULT_DASHBOARD))
    dashboard_parser.add_argument("--bundle-root", default=None)
    dashboard_parser.add_argument("--stats", default=str(DEFAULT_STATS))
    dashboard_parser.add_argument("--metrics", default=str(DEFAULT_RUN_METRICS))
    dashboard_parser.add_argument("--config", default=str(DEFAULT_GATE_CONFIG))
    dashboard_parser.set_defaults(func=cmd_dashboard)

    acceptance_parser = subparsers.add_parser("acceptance", help="Summarize acceptance metrics")
    acceptance_parser.add_argument("--metrics", default=str(DEFAULT_RUN_METRICS))
    acceptance_parser.add_argument("--stats", default=str(DEFAULT_STATS))
    acceptance_parser.add_argument("--gaps", default=str(DEFAULT_GAPS))
    acceptance_parser.set_defaults(func=cmd_acceptance)

    # consistency-run command
    consistency_run_parser = subparsers.add_parser(
        "consistency-run", help="Run fixed three-model consistency sample set"
    )
    consistency_run_parser.add_argument("--fixtures", default=str(DEFAULT_FIXTURES))
    consistency_run_parser.add_argument("--out", default=str(DEFAULT_CONSISTENCY))
    consistency_run_parser.add_argument("--outputs", default=str(DEFAULT_CONSISTENCY_OUTPUTS))
    consistency_run_parser.add_argument("--ontology", default=str(DEFAULT_ONTOLOGY))
    consistency_run_parser.add_argument("--rules", default=str(DEFAULT_RULES))
    consistency_run_parser.add_argument("--config", default=str(DEFAULT_GATE_CONFIG))
    consistency_run_parser.add_argument(
        "--bundle-root", default=None, help="Pinned version bundle root"
    )
    consistency_run_parser.set_defaults(func=cmd_consistency_run)

    # consistency command
    consistency_parser = subparsers.add_parser("consistency", help="Compute cross-model S")
    consistency_parser.add_argument("outputs", help="Model output artifacts JSON list")
    consistency_parser.add_argument("--config", default=str(DEFAULT_GATE_CONFIG))
    consistency_parser.add_argument(
        "--bundle-root", default=None, help="Pinned version bundle root"
    )
    consistency_parser.add_argument("--out", default=None, help="Write report JSON")
    consistency_parser.set_defaults(func=cmd_consistency)

    # capture-gaps command
    capture_parser = subparsers.add_parser("capture-gaps", help="Capture gate rejections as gaps")
    capture_parser.add_argument("event", help="Path to the event JSON file")
    capture_parser.add_argument("--snapshots", default=str(DEFAULT_SNAPSHOT_DIR))
    capture_parser.add_argument("--gaps", default=str(DEFAULT_GAPS), help="Gap pool JSONL path")
    capture_parser.add_argument("--ontology", default=str(DEFAULT_ONTOLOGY))
    capture_parser.add_argument("--rules", default=str(DEFAULT_RULES))
    capture_parser.add_argument(
        "--events-dir", default=str(DEFAULT_OUTPUT_DIR), help="Accepted event directory for links"
    )
    capture_parser.add_argument("--bundle-root", default=None, help="Pinned version bundle root")
    capture_parser.set_defaults(func=cmd_capture_gaps)

    # flywheel command
    flywheel_parser = subparsers.add_parser("flywheel", help="Run the full promotion flywheel")
    flywheel_parser.add_argument("job", help="Path to a flywheel job JSON")
    flywheel_parser.add_argument("--apply", action="store_true", help="Switch the version bundle")
    flywheel_parser.set_defaults(func=cmd_flywheel)

    # promote command
    promote_parser = subparsers.add_parser("promote", help="Adjudicate an asset promotion")
    promote_parser.add_argument("job", help="Path to a promotion job JSON")
    promote_parser.add_argument("--apply", action="store_true", help="Switch the version bundle")
    promote_parser.set_defaults(func=cmd_promote)

    rollback_parser = subparsers.add_parser("rollback", help="Roll current to a version")
    rollback_parser.add_argument("version", type=int)
    rollback_parser.add_argument(
        "--bundle-root", default=str(DEFAULT_BUNDLE_ROOT)
    )
    rollback_parser.set_defaults(func=cmd_rollback)

    # config command
    config_parser = subparsers.add_parser("config", help="Manage configuration")
    config_parser.add_argument("--show", action="store_true", help="Show current config")
    config_parser.set_defaults(func=cmd_config)

    # skills command
    skills_parser = subparsers.add_parser("skills", help="List available skills")
    skills_parser.set_defaults(func=cmd_skills)

    args = parser.parse_args()

    # Default to goal command with ai-intelligence skill
    if not args.command:
        args.command = "goal"
        args.goal = None
        args.max_iterations = 20
        args.timeout = 1800
        if args.skill is None:
            args.skill = "ai-intelligence"
        args.func = cmd_goal

    sys.exit(args.func(args))


if __name__ == "__main__":
    main()
