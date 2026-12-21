"""工具层原文快照：run_goal 调用抓取工具时同步冻结模型看到的原文。"""

from __future__ import annotations

import hashlib
import json
import os
from datetime import date, datetime
from pathlib import Path


def _snapshot_dir() -> Path | None:
    configured = os.environ.get("HARNESS_SNAPSHOT_DIR")
    return Path(configured) if configured else None


def save_tool_snapshot(text: str, tool_name: str, source_url: str, session_id: str) -> str | None:
    """按内容哈希落盘；未配置 HARNESS_SNAPSHOT_DIR 时跳过，保证单测不写仓库。"""
    base = _snapshot_dir()
    if base is None or not text:
        return None
    digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
    snapshot_id = f"tool-{date.today().strftime('%Y%m%d')}-{tool_name}-{digest[:12]}"
    target = base / snapshot_id
    target.mkdir(parents=True, exist_ok=True)
    snapshot_path = target / "snapshot.txt"
    meta_path = target / "snapshot.meta.json"
    if not snapshot_path.exists():
        snapshot_path.write_text(text, encoding="utf-8")
        meta = {
            "url": source_url,
            "fetched_at": datetime.now().astimezone().isoformat(),
            "tool": tool_name,
            "session_id": session_id,
            "sha256": digest,
            "encoding": "utf-8",
            "char_count": len(text),
        }
        meta_path.write_text(json.dumps(meta, sort_keys=True), encoding="utf-8")
    return snapshot_id
