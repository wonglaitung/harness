"""P0 事件契约：结构化事件 JSON 与冻结原文快照的元数据模型。"""

from __future__ import annotations

from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class SignalType(StrEnum):
    HK_STOCK_CONNECT_INFLOW = "hk_stock_connect_inflow"
    BUYBACK_WAVE = "buyback_wave"
    GAME_LICENSE = "game_license"
    INDEX_INCLUSION = "index_inclusion"
    SECTOR_RESONANCE = "sector_resonance"
    ANALYST_UPGRADE = "analyst_upgrade"
    BEAR_BULL_CERT = "bear_bull_cert"


class Direction(StrEnum):
    BULLISH = "看多"
    BEARISH = "看空"
    OBSERVE = "观望"
    UNVERIFIED = "待验证"


class MacroDirection(StrEnum):
    HIKE_UNENDED = "hike_unended"
    PAUSE = "pause"
    CUT_CYCLE = "cut_cycle"


class SourceGrade(StrEnum):
    OFFICIAL = "A"
    MEDIA = "B"
    SECONDARY = "C"


class ParserName(StrEnum):
    AMOUNT = "amount_regex_v1"
    DATE = "date_iso_v1"
    TEXT = "text_exact_v1"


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


class Provenance(BaseModel):
    model_config = ConfigDict(extra="forbid")

    model: str
    prompt_hash: str
    skill_version: str
    run_id: str


class EventDocument(BaseModel):
    model_config = ConfigDict(extra="forbid")

    event_id: str = Field(min_length=1)
    signal: SignalType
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
