"""Sequential 5-agent runner.

Order matters: each agent receives the typed outputs of all previous agents.
The runner measures per-agent latency and token estimates, builds the report
envelope, renders Markdown, and optionally serves a repeat run from an
input-hash cache (the same mechanism the Finance agent cites).
"""

from __future__ import annotations

import copy
import json
import time
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Iterator

from src import __version__
from src.agents.base import Agent, AgentContext
from src.agents.discovery import DiscoveryAgent
from src.agents.finance import FinanceAgent
from src.agents.legal_security import LegalSecurityAgent
from src.agents.video import VideoAgent
from src.agents.writer import WriterAgent
from src.config import Settings, get_settings
from src.digests import stage_digest
from src.leads import LEADS_BY_AGENT
from src.renderers.markdown import render_markdown
from src.schemas import (
    AgentRunInfo,
    AnalysisReport,
    InputSignals,
    Market,
    PhotoSignals,
    Purpose,
    ReportMeta,
)
from src.utils.security import sha256_12
from src.utils.text import detect_language, estimate_tokens, normalize, stable_seed

DEFAULT_AGENTS: tuple[Agent, ...] = (
    DiscoveryAgent(),
    VideoAgent(),
    WriterAgent(),
    FinanceAgent(),
    LegalSecurityAgent(),
)


@dataclass
class PipelineResult:
    report: AnalysisReport
    markdown: str

    @property
    def report_id(self) -> str:
        return self.report.meta.report_id


def _context_blob(ctx: AgentContext) -> str:
    parts = [ctx.memo, ctx.photo.model_dump_json()]
    for output in ctx.outputs.values():
        parts.append(output.model_dump_json())
    return "\n".join(parts)


class Pipeline:
    def __init__(
        self,
        settings: Settings | None = None,
        agents: tuple[Agent, ...] | None = None,
        cache_size: int = 16,
    ) -> None:
        self.settings = settings or get_settings()
        self.agents = agents or DEFAULT_AGENTS
        self._cache: dict[str, dict[str, Any]] = {}
        self._cache_size = cache_size

    # -- public ------------------------------------------------------------
    @property
    def agent_manifest(self) -> list[dict[str, Any]]:
        manifest: list[dict[str, Any]] = []
        for index, agent in enumerate(self.agents, start=1):
            entry: dict[str, Any] = {
                "id": agent.name,
                "persona": agent.persona,
                "stage": agent.stage,
                "index": index,
            }
            lead = LEADS_BY_AGENT.get(agent.name)
            if lead is not None:
                entry["lead"] = {
                    "name": lead.name,
                    "role": lead.role,
                    "title": lead.title,
                    "image": f"/static/img/leads/{lead.image}",
                    "metric_label": lead.metric_label,
                    "metric_unit": lead.metric_unit,
                }
            manifest.append(entry)
        return manifest

    def run(
        self,
        *,
        photo: PhotoSignals,
        memo: str,
        markets: list[Market],
        purpose: Purpose,
        security_evidence: dict[str, Any] | None = None,
        masked_entities: list[str] | None = None,
        use_cache: bool = True,
    ) -> PipelineResult:
        """Run the whole pipeline and return the finished result."""
        for step in self.iter_run(
            photo=photo,
            memo=memo,
            markets=markets,
            purpose=purpose,
            security_evidence=security_evidence,
            masked_entities=masked_entities,
            use_cache=use_cache,
        ):
            if step["event"] in {"pipeline_done", "cache_hit"}:
                return step["result"]
        raise RuntimeError("pipeline produced no result")  # pragma: no cover - defensive

    def iter_run(
        self,
        *,
        photo: PhotoSignals,
        memo: str,
        markets: list[Market],
        purpose: Purpose,
        security_evidence: dict[str, Any] | None = None,
        masked_entities: list[str] | None = None,
        use_cache: bool = True,
    ) -> Iterator[dict[str, Any]]:
        """Yield one step per agent as it really runs, then the finished result.

        Events, in order:
          ``agent_start``   {index, total, agent_id, persona, stage}
          ``agent_done``    {index, total, agent_id, ms, digest}
          ``pipeline_done`` {result}          (or ``cache_hit`` {result})

        ``ms`` is the measured wall time of that agent — the live view prints it
        as-is and never derives it from a clock or a guess.
        """
        started = time.perf_counter()
        normalized = normalize(memo)
        masked_memo = normalized
        findings: list[str] = []
        if masked_entities is not None:
            # Caller already masked the memo (HTTP layer) and reports what it masked.
            findings = list(masked_entities)
        elif self.settings.mask_pii:
            from src.utils.security import mask_pii

            masked_memo, findings = mask_pii(normalized)

        key = sha256_12(
            masked_memo,
            photo.sha256_12,
            ",".join(m.value for m in markets),
            purpose.value,
            self.settings.engine,
            __version__,
        )

        if use_cache and key in self._cache:
            cached = copy.deepcopy(self._cache[key])
            cached["meta"]["report_id"] = f"pvr_{uuid.uuid4().hex[:12]}"
            cached["meta"]["created_at"] = datetime.now(timezone.utc)
            cached["meta"]["cache_hit"] = True
            report = AnalysisReport.model_validate(cached)
            yield {
                "event": "cache_hit",
                "result": PipelineResult(report=report, markdown=render_markdown(report)),
            }
            return

        ctx = AgentContext(
            memo=masked_memo,
            photo=photo,
            markets=markets,
            purpose=purpose,
            seed=stable_seed(masked_memo, photo.sha256_12, ",".join(m.value for m in markets)),
            masked_entities=findings,
            security_evidence=security_evidence or {},
        )

        total_agents = len(self.agents)
        for index, agent in enumerate(self.agents, start=1):
            yield {
                "event": "agent_start",
                "index": index,
                "total": total_agents,
                "agent_id": agent.name,
                "persona": agent.persona,
                "stage": agent.stage,
            }
            context_chars = len(_context_blob(ctx))
            tokens_in = estimate_tokens(_context_blob(ctx))
            tick = time.perf_counter()
            output = agent.run(ctx)
            elapsed_ms = int((time.perf_counter() - tick) * 1000)
            ctx.add(agent.name, output)
            yield {
                "event": "agent_done",
                "index": index,
                "total": total_agents,
                "agent_id": agent.name,
                "ms": elapsed_ms,
                "digest": stage_digest(agent.name, output),
            }
            ctx.runs.append(
                AgentRunInfo(
                    agent=agent.name,
                    persona=agent.persona,
                    duration_ms=elapsed_ms,
                    context_chars=context_chars,
                    est_tokens_in=tokens_in,
                    est_tokens_out=estimate_tokens(output.model_dump_json()),
                )
            )

        total_ms = int((time.perf_counter() - started) * 1000)
        meta = ReportMeta(
            report_id=f"pvr_{uuid.uuid4().hex[:12]}",
            created_at=datetime.now(timezone.utc),
            engine=self.settings.engine,
            app_version=__version__,
            markets=markets,
            purpose=purpose,
            input=InputSignals(
                memo_masked=masked_memo,
                memo_language=detect_language(masked_memo),  # type: ignore[arg-type]
                memo_chars=len(masked_memo),
                memo_words=len(masked_memo.split()),
                masked_entities=findings,
                markets=markets,
                purpose=purpose,
                photo=photo,
            ),
            runs=ctx.runs,
            total_ms=total_ms,
            llm_cost_usd=0.0,
        )

        report = AnalysisReport(
            meta=meta,
            discovery=ctx.outputs["discovery"],  # type: ignore[arg-type]
            video=ctx.outputs["video"],  # type: ignore[arg-type]
            writer=ctx.outputs["writer"],  # type: ignore[arg-type]
            finance=ctx.outputs["finance"],  # type: ignore[arg-type]
            legal_security=ctx.outputs["legal_security"],  # type: ignore[arg-type]
        )
        markdown = render_markdown(report)

        if use_cache:
            if self._cache_size > 0 and len(self._cache) >= self._cache_size:
                self._cache.pop(next(iter(self._cache)))
            if self._cache_size > 0:
                self._cache[key] = json.loads(report.model_dump_json())

        yield {
            "event": "pipeline_done",
            "result": PipelineResult(report=report, markdown=markdown),
        }

    def clear_cache(self) -> None:
        self._cache.clear()
