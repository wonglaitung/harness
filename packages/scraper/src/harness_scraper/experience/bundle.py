"""运行时资产版本入口：所有读取统一走 current 指针。"""

from __future__ import annotations

from pathlib import Path

SCRAPER_ROOT = Path(__file__).parents[3]
DEFAULT_BUNDLE_ROOT = SCRAPER_ROOT / "assets" / "ontology"


def current_assets(root: Path | None = None) -> tuple[Path, Path, Path]:
    base = (root or DEFAULT_BUNDLE_ROOT) / "current"
    paths = (base / "ontology.yaml", base / "rules.yaml", base / "gate.yaml")
    if not all(path.is_file() for path in paths):
        raise FileNotFoundError(f"bundle_current_missing: {base}")
    return paths
