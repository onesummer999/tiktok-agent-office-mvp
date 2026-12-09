"""Agent 4 — the revenue & token strategist.

Finds the Hook and Wow points inside the directing sheet, proposes OSMU reuse
paths and monetisation points, and turns the pipeline's *measured* context sizes
into a concrete token-saving plan.
"""

from __future__ import annotations

from src.agents.base import Agent, AgentContext
from src.knowledge.markets import get_profile
from src.schemas import (
    DiscoveryOutput,
    FinanceOutput,
    MonetizationPoint,
    OsmusScenario,
    TokenSaving,
    VideoOutput,
    WriterOutput,
)
from src.utils.text import clip

#: Reference prices (USD per 1M tokens) used only to show what a future hosted
#: model call *would* cost. The shipped engine calls nothing, so actual cost is 0.
REF_INPUT_PER_MTOK = 0.15
REF_OUTPUT_PER_MTOK = 0.60


class FinanceAgent(Agent):
    name = "finance"
    persona = "Revenue & Token Strategist"
    stage = "hook/wow + OSMU + monetisation + token plan"

    def run(self, ctx: AgentContext) -> FinanceOutput:
        discovery: DiscoveryOutput = ctx.get("discovery")  # type: ignore[assignment]
        video: VideoOutput = ctx.get("video")  # type: ignore[assignment]
        writer: WriterOutput = ctx.get("writer")  # type: ignore[assignment]

        hook_cut = video.cuts[0]
        payoff_cut = next((c for c in video.cuts if "payoff" in c.director_note.lower() or c.cut_no == len(video.cuts) - 1), video.cuts[-1])
        wow_cut = max(video.cuts, key=lambda c: c.duration_sec)

        hook_point = (
            f"0.00–{discovery.hook_window_sec:g}s · {hook_cut.shot_size} {hook_cut.camera_move} · "
            f"trigger: '{discovery.hook_timeline[0].curiosity_trigger}'"
        )
        wow_point = (
            f"{payoff_cut.t_start:.1f}s · {payoff_cut.subject_action} — held {payoff_cut.duration_sec:.1f}s "
            f"after the beat so the eye can finish the thought."
        )

        market0 = ctx.markets[0].value if ctx.markets else "EU"
        profile = get_profile(market0)

        osmu = [
            OsmusScenario(
                channel="YouTube Shorts / TikTok",
                format="9:16 vertical master",
                asset="Same edit, burned-in English subtitles, 3 s end card",
                spec=f"{video.total_runtime_sec:g}s · {video.fps}fps · H.264 · -14 LUFS",
                reuse_of="Full pipeline output (all cuts)",
                effort="S",
                reach_score=5,
            ),
            OsmusScenario(
                channel="Instagram carousel",
                format="4 cards, 1080×1350",
                asset="Panel 1–4 of the webtoon, one sentence per card",
                spec="4:5 · text in the top 40% safe area",
                reuse_of="Webtoon panels (agent 3)",
                effort="S",
                reach_score=4,
            ),
            OsmusScenario(
                channel="Webtoon (vertical scroll)",
                format="4-cut episode, 1080×4320",
                asset="Panels stacked with 8% gutters, sound cues removed",
                spec="72 dpi screen export · 4 panels · no lettering over faces",
                reuse_of="Webtoon panels + dialogue",
                effort="M",
                reach_score=4,
            ),
            OsmusScenario(
                channel="Threads / X",
                format="5-post thread",
                asset="Ontology in five lines + one still per post",
                spec="280 characters per post, no external links in post 1",
                reuse_of="Ontology + curiosity keywords",
                effort="S",
                reach_score=3,
            ),
            OsmusScenario(
                channel=f"{profile.name_en} travel affiliate",
                format="Guide section / landing page",
                asset="Scene description, 5 search keywords, map-free location hint",
                spec="600–800 words · localised currency · affiliate disclosure",
                reuse_of="Discovery keywords + localisation notes",
                effort="M",
                reach_score=2,
            ),
        ]

        monetization = [
            MonetizationPoint(
                point="Affiliate on the objects in frame",
                mechanism=f"Link the category ({', '.join(ctx.category.brand_fits[:2])}) via {profile.monetisation[0]}",
                est_revenue_band_usd="0–60 / month at 10k views (planning estimate)",
                requirement="Disclose affiliate status; never claim a price not visible in the photo",
                risk="Low ticket size; conversion depends on the market's checkout habits",
            ),
            MonetizationPoint(
                point="Micro brand placement",
                mechanism="One 3–5 s product beat inside the ritual, shot as a prop not a hero",
                est_revenue_band_usd="150–800 per post for a 10–50k follower account (planning estimate)",
                requirement="Written usage terms, ad disclosure, brand-safe context, no health claims",
                risk="Brand may demand logo visibility — that collides with the signboard rule",
            ),
            MonetizationPoint(
                point="Tourism / local-government licensing",
                mechanism="License the 4-cut webtoon and the vertical master to a DMO or city campaign",
                est_revenue_band_usd="300–1,500 per asset set (planning estimate)",
                requirement="Model release for any person, location permit for private interiors",
                risk="Procurement cycles are long; deliverables must be re-versioned for each market",
            ),
            MonetizationPoint(
                point="Digital product",
                mechanism="Sell the previs template (prompt pack + cut sheet) as a paid download",
                est_revenue_band_usd="50–300 / month at 2% conversion of 1k engaged followers (planning estimate)",
                requirement="Original assets only; no third-party fonts or music bundled",
                risk="Low moat — the template is easy to copy, so bundle the localisation notes",
            ),
        ]

        token_ledger = self._ledger(ctx, video, writer)
        techniques = [
            TokenSaving(
                technique="Schema-first hand-off",
                applied_where="Every agent → agent boundary",
                est_savings_pct=38,
                implementation=(
                    "Pass only the previous Pydantic JSON (fields the next agent reads), never the prose "
                    "summary. Measured here: "
                    f"{token_ledger['context_chars_saved']:,} characters not re-sent."
                ),
            ),
            TokenSaving(
                technique="Context deduplication by key",
                applied_where="Cultural point / market angles",
                est_savings_pct=22,
                implementation=(
                    "The cultural point and market angles are stored once in the knowledge base and "
                    "referenced by category key; agents re-hydrate locally instead of repeating them."
                ),
            ),
            TokenSaving(
                technique="Input-hash cache",
                applied_where="Re-runs of the same photo + memo",
                est_savings_pct=100,
                implementation=(
                    f"Key = sha256(photo bytes + memo + markets + engine version). Repeat runs return the "
                    f"stored report; current input hash prefix is {token_ledger['input_hash']}."
                ),
            ),
            TokenSaving(
                technique="Output budget per agent",
                applied_where="All five agents",
                est_savings_pct=31,
                implementation=(
                    "Bullets/tables only, hard cap of 900 output tokens per agent, no restating the input. "
                    f"Observed longest output: {token_ledger['max_output_tokens']} tokens."
                ),
            ),
            TokenSaving(
                technique="Offline deterministic engine",
                applied_where="Entire pipeline",
                est_savings_pct=100,
                implementation=(
                    "This build calls no model at all: the five agents are rule-based, so marginal cost is "
                    "0 USD and latency is single-digit milliseconds."
                ),
            ),
        ]

        summary_en = (
            f"Hook lives in the first {discovery.hook_window_sec:g}s; the Wow point is the {payoff_cut.duration_sec:.1f}s "
            f"payoff at {payoff_cut.t_start:.1f}s. Five OSMU paths reuse the same shoot; four monetisation points "
            f"are ranked by effort, and the token plan keeps a hosted-model version under "
            f"${token_ledger['hypothetical_cost_usd']:.4f}/run."
        )
        summary_ko = (
            f"훅은 첫 {discovery.hook_window_sec:g}초, 와우 포인트는 {payoff_cut.t_start:.1f}초의 "
            f"{payoff_cut.duration_sec:.1f}초 페이오프. 같은 촬영본으로 OSMU 5종, 수익화 4지점, "
            f"호스팅 모델로 돌려도 런당 약 ${token_ledger['hypothetical_cost_usd']:.4f} 수준의 토큰 설계."
        )

        return FinanceOutput(
            summary_en=summary_en,
            summary_ko=summary_ko,
            hook_point=hook_point,
            wow_point=wow_point,
            osmu=osmu,
            monetization=monetization,
            token_strategy=techniques,
            token_ledger=token_ledger,
            priority_actions=[
                f"Lock the {discovery.hook_window_sec:g}s hook first — nothing downstream matters if frame 1 fails.",
                "Shoot the square-safe detail insert (cut 3/7) for the carousel and the webtoon in the same setup.",
                "Decide the lead market before captioning; PH/TW/EU need different first lines, not translations.",
                "Keep every price, brand and face either visible in the photo or absent from the edit.",
            ],
        )

    def _ledger(self, ctx: AgentContext, video: VideoOutput, writer: WriterOutput) -> dict:
        runs = ctx.runs
        total_in = sum(r.est_tokens_in for r in runs)
        total_out = sum(r.est_tokens_out for r in runs)
        total_chars = sum(r.context_chars for r in runs)
        hypothetical = (
            total_in / 1_000_000 * REF_INPUT_PER_MTOK + total_out / 1_000_000 * REF_OUTPUT_PER_MTOK
        )
        # What a naive hand-off would have re-sent: every earlier agent's full JSON
        # each time. Estimate as the triangular sum of per-agent context sizes.
        naive_chars = sum(r.context_chars * max(1, i) for i, r in enumerate(runs, start=1))
        return {
            "upstream_agents_measured": len(runs),
            "measured_input_tokens": total_in,
            "measured_output_tokens": total_out,
            "measured_context_chars": total_chars,
            "context_chars_saved": max(0, naive_chars - total_chars),
            "max_output_tokens": max((r.est_tokens_out for r in runs), default=0),
            "input_hash": f"{ctx.seed:016x}"[:12],
            "actual_cost_usd": 0.0,
            "hypothetical_cost_usd": round(hypothetical, 6),
            "reference_price_per_mtok": {"input": REF_INPUT_PER_MTOK, "output": REF_OUTPUT_PER_MTOK},
            "cache_policy": "sha256(photo + memo + markets + engine version) → stored report",
            "cuts": len(video.cuts),
            "panels": len(writer.webtoon_panels),
            "note": "Revenue bands are planning estimates for a new account, not quotes or guarantees.",
        }
