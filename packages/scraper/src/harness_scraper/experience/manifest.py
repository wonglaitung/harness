"""冻结输入 manifest：记录代码/模型/提示词/工具/快照/资产摘要，并支持只重放 gate。"""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
from typing import Any

import yaml

from harness_scraper.experience.extract import SYSTEM_PROMPT
from harness_scraper.experience.gate import collect_related_event_ids, validate_event

_TOOL_PACKAGES = ("akshare", "yfinance", "aiohttp", "pydantic", "PyYAML")


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _commit_sha() -> str:
    env = os.environ.get("GITHUB_SHA") or os.environ.get("HARNESS_COMMIT_SHA")
    if env:
        return env
    try:
        result = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return "unknown"
    return result.stdout.strip() if result.returncode == 0 else "unknown"


def _tool_versions() -> dict[str, str]:
    result: dict[str, str] = {}
    for package in _TOOL_PACKAGES:
        try:
            result[package] = version(package)
        except PackageNotFoundError:
            result[package] = "not-installed"
    return result


def _snapshot_hashes(snapshot_dir: Path) -> dict[str, str]:
    hashes: dict[str, str] = {}
    for meta_path in sorted(snapshot_dir.glob("*/snapshot.meta.json")):
        try:
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
            hashes[meta_path.parent.name] = str(meta.get("sha256", ""))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError):
            continue
    return hashes


def build_manifest(
    run_id: str,
    model: str,
    snapshot_dir: Path,
    event_paths: list[str],
    ontology_path: Path,
    rules_path: Path,
    config_path: Path,
) -> dict[str, Any]:
    gate_data = yaml.safe_load(config_path.read_text(encoding="utf-8")) or {}
    events = [
        {
            "path": str(path),
            "sha256": _sha256(Path(path)),
            "ok": True,
        }
        for path in sorted(event_paths)
    ]
    return {
        "run_id": run_id,
        "code_commit": _commit_sha(),
        "model": model,
        "prompt_hash": hashlib.sha256(SYSTEM_PROMPT.encode("utf-8")).hexdigest(),
        "skill_version": "0.1.0",
        "tool_versions": _tool_versions(),
        "snapshots": _snapshot_hashes(snapshot_dir),
        "gate_version": int(gate_data.get("version", 0)),
        "gate_digest": _sha256(config_path),
        "ontology_digest": _sha256(ontology_path),
        "rules_digest": _sha256(rules_path),
        "snapshot_dir": str(snapshot_dir),
        "ontology_path": str(ontology_path),
        "rules_path": str(rules_path),
        "events": events,
    }


def write_manifest(path: Path, manifest: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp_path = path.with_name(f".{path.name}.tmp")
    temp_path.write_text(
        json.dumps(manifest, sort_keys=True, ensure_ascii=False), encoding="utf-8"
    )
    os.replace(temp_path, path)


def replay_manifest(manifest_path: Path) -> dict[str, Any]:
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    mismatches: list[str] = []
    events = manifest.get("events", [])
    known_event_ids = collect_related_event_ids(Path(item["path"]) for item in events)
    for event in events:
        report = validate_event(
            Path(event["path"]),
            Path(manifest["snapshot_dir"]),
            Path(manifest["ontology_path"]),
            Path(manifest["rules_path"]),
            known_event_ids,
        )
        if report.ok != bool(event.get("ok")):
            mismatches.append(str(event["path"]))
    return {"events": len(events), "mismatches": sorted(mismatches), "ok": not mismatches}
