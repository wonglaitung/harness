"""P0 事件契约：结构化事件 JSON 与冻结原文快照的元数据模型。"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

Direction = Literal["看多", "看空", "观望", "待验证"]
MacroDirection = Literal["hike_unended", "pause", "cut_cycle"]
SourceGrade = Literal["A", "B", "C"]
ParserName = Literal[
    "amount_regex_v1",
    "date_iso_v1",
    "date_month_day_v1",
    "text_exact_v1",
]


class Subject(BaseModel):
    model_config = ConfigDict(extra="forbid")

    type: Literal["stock", "index", "sector", "policy", "institution"]
    code: str


class Facts(BaseModel):
    model_config = ConfigDict(extra="forbid")

    event_date: str
    effective_date: str | None = None
    amount: int | None = None
    unit: str | None = None
    source_grade: SourceGrade
    source_url: str
    as_of: str


class Locator(BaseModel):
    model_config = ConfigDict(extra="forbid")

    char_start: int = Field(ge=0)
    char_end: int = Field(ge=1)


class Evidence(BaseModel):
    model_config = ConfigDict(extra="forbid")

    field: str
    snapshot_id: str
    locator: Locator
    quote: str
    parsed_value: str | int
    parser: ParserName


class Judgment(BaseModel):
    model_config = ConfigDict(extra="forbid")

    direction: Direction
    macro_direction: MacroDirection
    position_cap: float = Field(ge=0, le=1)
    horizon: int = Field(ge=1, le=30)
    abstain_reason: str | None = None
    rationale: str = Field(min_length=20)


class Conflict(BaseModel):
    model_config = ConfigDict(extra="forbid")

    field: str
    values: list[str]
    source_grades: list[SourceGrade]

    @model_validator(mode="after")
    def _check_shape(self):
        if len(self.values) < 2:
            raise ValueError("conflict_requires_two_values")
        if len(set(self.values)) < 2:
            raise ValueError("conflict_values_identical")
        if len(self.source_grades) != len(self.values):
            raise ValueError("conflict_grade_count_mismatch")
        return self


class Provenance(BaseModel):
    model_config = ConfigDict(extra="forbid")

    model: str
    prompt_hash: str
    skill_version: str
    run_id: str
    suggested_signal: str | None = None
    asset_version: str = Field(min_length=1)
    rule_id: str = Field(min_length=1)
    effective_date_required: bool


class EventDocument(BaseModel):
    model_config = ConfigDict(extra="forbid")

    event_id: str = Field(min_length=1)
    signal: str
    subject: Subject
    facts: Facts
    evidence: list[Evidence]
    judgment: Judgment
    links: list[str]
    unmapped: list[str]
    findings: list[str]
    conflicts: list[Conflict]
    provenance: Provenance


class SnapshotMeta(BaseModel):
    model_config = ConfigDict(extra="forbid")

    url: str
    fetched_at: str
    sha256: str
    encoding: str
    char_count: int = Field(ge=0)
    tool: str | None = None
    session_id: str | None = None


class GateCheck(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    passed: bool
    detail: str


class GateReport(BaseModel):
    model_config = ConfigDict(extra="forbid")

    ok: bool
    checks: list[GateCheck]
    errors: list[str]
    warnings: list[str]
