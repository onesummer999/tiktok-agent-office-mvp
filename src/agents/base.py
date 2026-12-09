"""Shared agent scaffolding.

An agent is a pure function of the accumulated context: it reads the inputs and
the previous agents' typed outputs, and returns one Pydantic model. No network,
no clock-dependent branching beyond the run timer, no randomness.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from pydantic import BaseModel

from src.knowledge.cultural_points import Category, DEFAULT_CATEGORY
from src.schemas import Market, PhotoSignals, Purpose, ReportMeta, AgentRunInfo


@dataclass
class AgentContext:
    memo: str
    photo: PhotoSignals
    markets: list[Market]
    purpose: Purpose
    seed: int
    category: Category = DEFAULT_CATEGORY
    category_confidence: float = 0.4
    keywords: list[str] = field(default_factory=list)
    modifiers: dict[str, Any] = field(default_factory=dict)
    masked_entities: list[str] = field(default_factory=list)
    outputs: dict[str, BaseModel] = field(default_factory=dict)
    runs: list[AgentRunInfo] = field(default_factory=list)
    security_evidence: dict[str, Any] = field(default_factory=dict)
    meta: ReportMeta | None = None

    def add(self, key: str, output: BaseModel) -> None:
        self.outputs[key] = output

    def get(self, key: str) -> BaseModel:
        try:
            return self.outputs[key]
        except KeyError as exc:  # pragma: no cover - pipeline ordering guarantee
            raise RuntimeError(f"Agent '{key}' has not run yet") from exc

    @property
    def total_runtime_hint(self) -> tuple[int, int]:
        discovery = self.outputs.get("discovery")
        if discovery is not None:
            return discovery.suggested_runtime_range  # type: ignore[attr-defined]
        return (21, 30)


class Agent:
    name: str = "agent"
    persona: str = "agent"
    stage: str = ""

    def run(self, ctx: AgentContext) -> BaseModel:  # pragma: no cover - interface
        raise NotImplementedError
