"""股票分析经验资产的 P0 契约与确定性闸门。"""

from harness_scraper.experience.assets import AssetError, load_assets
from harness_scraper.experience.config import GateConfig, load_gate_config
from harness_scraper.experience.evalsets import EvalSample, EvalSplit, split_eval_sets
from harness_scraper.experience.gate import validate_event
from harness_scraper.experience.labels import LabelResult, PriceCase, compute_label, compute_labels
from harness_scraper.experience.logging import emit_gate_event
from harness_scraper.experience.models import EventDocument, GateReport, SnapshotMeta

__all__ = [
    "AssetError",
    "EventDocument",
    "EvalSample",
    "EvalSplit",
    "GateConfig",
    "GateReport",
    "LabelResult",
    "PriceCase",
    "SnapshotMeta",
    "compute_label",
    "compute_labels",
    "emit_gate_event",
    "load_assets",
    "load_gate_config",
    "split_eval_sets",
    "validate_event",
]
