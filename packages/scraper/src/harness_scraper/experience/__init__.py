"""股票分析经验资产的 P0/P1 契约、闸门与指标。"""

from harness_scraper.experience.assets import AssetError, load_assets
from harness_scraper.experience.config import GateConfig, load_gate_config
from harness_scraper.experience.evalsets import EvalSample, EvalSplit, split_eval_sets
from harness_scraper.experience.gate import validate_event
from harness_scraper.experience.labels import LabelResult, PriceCase, compute_label, compute_labels
from harness_scraper.experience.ledger import LabelRecord, load_ledger, upsert_labels
from harness_scraper.experience.logging import emit_gate_event
from harness_scraper.experience.metrics import BootstrapCI, MetricReport, compute_metrics
from harness_scraper.experience.models import EventDocument, GateReport, SnapshotMeta

__all__ = [
    "AssetError",
    "BootstrapCI",
    "EventDocument",
    "EvalSample",
    "EvalSplit",
    "GateConfig",
    "GateReport",
    "LabelRecord",
    "LabelResult",
    "MetricReport",
    "PriceCase",
    "SnapshotMeta",
    "compute_label",
    "compute_labels",
    "compute_metrics",
    "emit_gate_event",
    "load_assets",
    "load_gate_config",
    "load_ledger",
    "split_eval_sets",
    "upsert_labels",
    "validate_event",
]
