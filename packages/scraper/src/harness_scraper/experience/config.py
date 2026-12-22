"""P0.5 冻结配置：标签口径、组合指标门槛、审查模型与评测切分。"""

from __future__ import annotations

from pathlib import Path

import yaml
from pydantic import BaseModel, ConfigDict, Field, model_validator


class LabelThresholds(BaseModel):
    model_config = ConfigDict(extra="forbid")

    hit: float = Field(gt=0)
    adverse: float = Field(lt=0)
    excess_clip: float = Field(gt=0)
    invalid_excess: float = Field(le=0)


class LabelSpec(BaseModel):
    model_config = ConfigDict(extra="forbid")

    horizon_trading_days: int = Field(gt=0)
    entry: str
    thresholds: LabelThresholds
    benchmark_by_signal: dict[str, str]

    @model_validator(mode="after")
    def _check_entry(self):
        if self.entry != "next_open":
            raise ValueError("label_spec.entry must be next_open")
        if self.thresholds.excess_clip <= self.thresholds.hit:
            raise ValueError("excess_clip must exceed hit")
        if not self.benchmark_by_signal:
            raise ValueError("benchmark_by_signal is empty")
        return self


class MetricsConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    weights: dict[str, float]
    coverage_min: float = Field(ge=0, le=1)
    coverage_regression: float = Field(ge=0, le=1)
    abstention_max: float = Field(ge=0, le=1)
    mix_drift_max: float = Field(ge=0, le=1)
    invalid_rate_max: float = Field(ge=0, le=1)
    consistency_min: float = Field(ge=0, le=1)
    consistency_models: list[str] = Field(min_length=1)
    consistency_fixture_ids: list[str] = Field(min_length=1)
    min_valid_samples: int = Field(ge=30)
    bootstrap_samples: int = Field(ge=100)
    bootstrap_seed: int
    ci_alpha: float = Field(gt=0, lt=1)
    audit_degradation_runs: int = Field(gt=0)

    @model_validator(mode="after")
    def _check_weights(self):
        if set(self.weights) != {"A", "R", "S", "F"}:
            raise ValueError("weights must contain exactly A, R, S, F")
        if any(weight < 0 for weight in self.weights.values()):
            raise ValueError("weights must be non-negative")
        if abs(sum(self.weights.values()) - 1.0) > 1e-9:
            raise ValueError("weights must sum to 1.0")
        if len(set(self.consistency_models)) != len(self.consistency_models):
            raise ValueError("consistency_models must be unique")
        if len(set(self.consistency_fixture_ids)) != len(self.consistency_fixture_ids):
            raise ValueError("consistency_fixture_ids must be unique")
        return self


class ReviewConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    proposer_model: str = Field(min_length=1)
    reviewer_model: str = Field(min_length=1)
    require_distinct: bool

    @model_validator(mode="after")
    def _check_distinct(self):
        if self.require_distinct and self.proposer_model == self.reviewer_model:
            raise ValueError("proposer_model and reviewer_model must differ")
        return self


class EvalSetsConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    validation_days: int = Field(gt=0)
    boundary_clear_days: int = Field(gt=0)
    audit_ratio: float = Field(gt=0, lt=1)
    audit_salt: str = Field(min_length=1)
    audit_event_ids: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def _check_windows(self):
        if self.boundary_clear_days >= self.validation_days:
            raise ValueError("boundary_clear_days must be less than validation_days")
        if len(set(self.audit_event_ids)) != len(self.audit_event_ids):
            raise ValueError("audit_event_ids must be unique")
        return self


class GateConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    version: int = Field(gt=0)
    label_spec: LabelSpec
    metrics: MetricsConfig
    review: ReviewConfig
    eval_sets: EvalSetsConfig


def load_gate_config(path: Path) -> GateConfig:
    """加载并冻结校验评测配置；任何口径不合法即拒绝。"""
    if not path.is_file():
        raise ValueError(f"gate_config_not_found: {path.name}")
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    return GateConfig.model_validate(data)
