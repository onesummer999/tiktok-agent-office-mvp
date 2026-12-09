"""Pydantic contracts shared by the HTTP layer, the agent pipeline and exporters.

Design rules
------------
* Every agent returns one *typed* object, so the JSON report, the Markdown
  report and any downstream n8n / MCP / extension consumer read the same shape.
* Fields carry ``description`` because this module doubles as the public schema
  served at ``/api/schema/report``.
* Nothing here depends on FastAPI, so agents stay unit-testable in isolation.
"""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class Market(str, Enum):
    """Distribution markets the story is localised for."""

    PH = "PH"
    TW = "TW"
    EU = "EU"


class Purpose(str, Enum):
    """Why the clip is being made; nudges framing and monetisation advice."""

    PERSONAL = "personal"
    TOURISM = "tourism"
    BRAND = "brand"
    CREATOR = "creator"


# --------------------------------------------------------------------------- #
# Photo + input signals
# --------------------------------------------------------------------------- #
class PhotoSignals(BaseModel):
    """Derived, non-identifying measurements of the uploaded photo.

    The original bytes are never kept: the photo is re-encoded without EXIF and
    only these aggregate numbers plus the sanitised preview are used.
    """

    model_config = ConfigDict(extra="forbid")

    width: int
    height: int
    aspect_ratio: float
    orientation: Literal["portrait", "landscape", "square"]
    source_format: str
    brightness: float = Field(ge=0, le=1, description="Mean luminance, 0-1.")
    contrast: float = Field(ge=0, le=1, description="Normalised luminance std-dev.")
    saturation: float = Field(ge=0, le=1)
    warmth: float = Field(ge=-1, le=1, description="Red minus blue bias, -1 cool / +1 warm.")
    edge_density: float = Field(ge=0, le=1, description="Proxy for visual busyness.")
    light_profile: str = Field(description="Human-readable lighting guess, e.g. indoor fluorescent.")
    light_confidence: float = Field(ge=0, le=1)
    dominant_colors: list[str] = Field(description="Hex colours, most frequent first (max 4).")
    color_names: list[str] = Field(description="Plain-language names for the palette.")
    composition_hint: str
    visual_busyness: Literal["low", "medium", "high"] = "medium"
    exif_present: bool
    gps_stripped: bool
    bytes_in: int
    sha256_12: str


class InputSignals(BaseModel):
    """What the pipeline knows about the request before agent 1 runs."""

    memo_masked: str
    memo_language: Literal["ko", "en", "mixed"]
    memo_chars: int
    memo_words: int
    masked_entities: list[str] = Field(default_factory=list)
    markets: list[Market]
    purpose: Purpose
    photo: PhotoSignals


# --------------------------------------------------------------------------- #
# Agent 1 — Discovery
# --------------------------------------------------------------------------- #
class ReferencePattern(BaseModel):
    model_config = ConfigDict(extra="forbid")

    pattern_id: str
    name: str
    view_band: Literal["100k+", "500k+", "1m+"]
    structure: list[str] = Field(description="Beat skeleton of the reference, abstracted.")
    borrowed_element: str = Field(description="Structure only — never footage, audio or likeness.")
    why_it_travels: str
    guardrail: str


class Ontology(BaseModel):
    model_config = ConfigDict(extra="forbid")

    core_object: str
    cultural_point: str
    tension: str
    payoff: str
    universal_emotion: str
    localisation_bridge: str


class CuriosityKeyword(BaseModel):
    model_config = ConfigDict(extra="forbid")

    market: Market
    keyword: str
    search_intent: str
    why_it_travels: str
    capture_hint: str


class HookBeat(BaseModel):
    """One 0.3-second slice of the opening timeline."""

    model_config = ConfigDict(extra="forbid")

    t_start: float
    t_end: float
    visual_stimulus: str
    emotion_shift: str
    curiosity_trigger: str
    transition: str


class DiscoveryOutput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    agent: Literal["discovery"] = "discovery"
    persona: str = "0.3s Ontology Analyst"
    summary_en: str
    summary_ko: str
    scene_category: str
    scene_category_ko: str
    category_confidence: float = Field(ge=0, le=1)
    scene_read: str
    ontology: Ontology
    reference_patterns: list[ReferencePattern]
    global_curiosity_keywords: list[CuriosityKeyword]
    hook_timeline: list[HookBeat]
    hook_window_sec: float
    narrative_load: Literal["low", "medium", "high"]
    suggested_runtime_range: tuple[int, int]
    ip_flags: list[str] = Field(default_factory=list)
    confidence: float = Field(ge=0, le=1)


# --------------------------------------------------------------------------- #
# Agent 2 — Video
# --------------------------------------------------------------------------- #
class Cut(BaseModel):
    model_config = ConfigDict(extra="forbid")

    cut_no: int
    t_start: float
    t_end: float
    duration_sec: float
    shot_size: str = Field(description="ECU / CU / MCU / MS / WS / insert …")
    camera_move: str = Field(description="Tilt, zoom, POV shift, whip pan, handheld drift …")
    angle_composition: str
    subject_action: str
    transition: str
    edit_rhythm: str
    audio_sfx: str
    on_screen_text: str
    director_note: str


class VideoOutput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    agent: Literal["video"] = "video"
    persona: str = "10-year TikTok Director"
    summary_en: str
    summary_ko: str
    total_runtime_sec: float
    fps: int = 30
    aspect_ratio: str = "9:16"
    beat_sync_bpm: int
    runtime_rationale: str
    cuts: list[Cut]
    editing_rhythm_map: list[str]
    camera_grammar: list[str]
    equipment_min: list[str]
    shooting_checklist: list[str]


# --------------------------------------------------------------------------- #
# Agent 3 — Writer
# --------------------------------------------------------------------------- #
class Panel(BaseModel):
    """One of the four webtoon panels."""

    model_config = ConfigDict(extra="forbid")

    cut_no: int
    panel_index: int = Field(ge=1, le=4)
    layout: str
    visual_description: str
    dialogue: str
    subtitle_en: str
    narration: str
    sound_fx: str


class ScriptBeat(BaseModel):
    model_config = ConfigDict(extra="forbid")

    beat: str
    t_start: float
    t_end: float
    voiceover: str
    on_screen_caption: str
    localized_lines: dict[str, str] = Field(
        description="Short in-market lines keyed by market code (PH/TW/EU)."
    )


class WriterOutput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    agent: Literal["writer"] = "writer"
    persona: str = "30-year Global Storyteller"
    summary_en: str
    summary_ko: str
    logline: str
    story_core: str
    emotional_arc: list[str]
    webtoon_panels: list[Panel]
    shortform_script: list[ScriptBeat]
    localisation_notes: dict[str, list[str]]
    continuity_notes: list[str]
    do_not_say: list[str]


# --------------------------------------------------------------------------- #
# Agent 4 — Finance
# --------------------------------------------------------------------------- #
class OsmusScenario(BaseModel):
    model_config = ConfigDict(extra="forbid")

    channel: str
    format: str
    asset: str
    spec: str
    reuse_of: str
    effort: Literal["S", "M", "L"]
    reach_score: int = Field(ge=1, le=5)


class MonetizationPoint(BaseModel):
    model_config = ConfigDict(extra="forbid")

    point: str
    mechanism: str
    est_revenue_band_usd: str
    requirement: str
    risk: str


class TokenSaving(BaseModel):
    model_config = ConfigDict(extra="forbid")

    technique: str
    applied_where: str
    est_savings_pct: int = Field(ge=0, le=100)
    implementation: str


class FinanceOutput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    agent: Literal["finance"] = "finance"
    persona: str = "Revenue & Token Strategist"
    summary_en: str
    summary_ko: str
    hook_point: str
    wow_point: str
    osmu: list[OsmusScenario]
    monetization: list[MonetizationPoint]
    token_strategy: list[TokenSaving]
    token_ledger: dict[str, Any]
    priority_actions: list[str]


# --------------------------------------------------------------------------- #
# Agent 5 — Legal & Security
# --------------------------------------------------------------------------- #
class SecurityCheck(BaseModel):
    model_config = ConfigDict(extra="forbid")

    control: str
    status: Literal["pass", "partial", "fail"]
    evidence: str
    residual_risk: str


class LegalItem(BaseModel):
    model_config = ConfigDict(extra="forbid")

    area: str
    item: str
    scope: str
    status: Literal["pass", "action-required", "review"]
    action: str


class LegalSecurityOutput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    agent: Literal["legal_security"] = "legal_security"
    persona: str = "Compliance & Security Auditor"
    summary_en: str
    summary_ko: str
    security_checks: list[SecurityCheck]
    pii_masking_report: list[str]
    legal_checklist: list[LegalItem]
    market_compliance: dict[str, list[str]]
    pre_publish_gate: list[str]
    disclaimer: str


# --------------------------------------------------------------------------- #
# Report
# --------------------------------------------------------------------------- #
class AgentRunInfo(BaseModel):
    model_config = ConfigDict(extra="forbid")

    agent: str
    persona: str
    duration_ms: int
    context_chars: int
    est_tokens_in: int
    est_tokens_out: int


class ReportMeta(BaseModel):
    model_config = ConfigDict(extra="forbid")

    report_id: str
    created_at: datetime
    engine: str
    app_version: str
    markets: list[Market]
    purpose: Purpose
    input: InputSignals
    runs: list[AgentRunInfo]
    total_ms: int
    llm_cost_usd: float = 0.0
    cache_hit: bool = False


class AnalysisReport(BaseModel):
    """The single object every surface (web, JSON, Markdown, n8n) reads."""

    model_config = ConfigDict(extra="forbid")

    meta: ReportMeta
    discovery: DiscoveryOutput
    video: VideoOutput
    writer: WriterOutput
    finance: FinanceOutput
    legal_security: LegalSecurityOutput


class AnalyzeResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    session_id: str
    report_id: str
    report: AnalysisReport
    markdown: str
    json_url: str
    markdown_url: str
    preview_url: str
