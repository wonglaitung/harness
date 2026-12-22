"""运行时资产版本入口：所有读取统一走 current 指针。"""

from __future__ import annotations

import hashlib
from pathlib import Path

SCRAPER_ROOT = Path(__file__).parents[3]
DEFAULT_BUNDLE_ROOT = SCRAPER_ROOT / "assets" / "ontology"


def current_assets(root: Path | None = None) -> tuple[Path, Path, Path]:
    base = (root or DEFAULT_BUNDLE_ROOT) / "current"
    paths = (base / "ontology.yaml", base / "rules.yaml", base / "gate.yaml")
    if not all(path.is_file() for path in paths):
        raise FileNotFoundError(f"bundle_current_missing: {base}")
    return paths


def asset_version_for(ontology_path: Path) -> str:
    resolved = ontology_path.resolve()
    if resolved.parent.parent.name == "v":
        return f"v{resolved.parent.name}"
    digest = hashlib.sha256(resolved.read_bytes()).hexdigest()[:12]
    return f"local-{digest}"
