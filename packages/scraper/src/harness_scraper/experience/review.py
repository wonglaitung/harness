"""独立审查：校验审查结论来自配置的审查模型且明确批准。"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict

from harness_scraper.experience.config import GateConfig


class ReviewVerdict(BaseModel):
    model_config = ConfigDict(extra="forbid")

    patch_id: str
    reviewer_model: str
    decision: Literal["approve", "reject"]
    reasons: list[str]


def validate_review(verdict: ReviewVerdict, config: GateConfig) -> list[str]:
    """返回错误信息；空列表表示审查通过。"""
    errors: list[str] = []
    if verdict.reviewer_model != config.review.reviewer_model:
        errors.append("reviewer_model_mismatch")
    if config.review.require_distinct and verdict.reviewer_model == config.review.proposer_model:
        errors.append("review_not_independent")
    if verdict.decision != "approve":
        errors.append("review_rejected")
    if not verdict.reasons:
        errors.append("review_missing_reasons")
    return errors
