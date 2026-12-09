"""Agent 3 — the 30-year global storyteller.

Turns the hacking data (agent 1) and the directing plan (agent 2) into:
* a 4-cut webtoon script (panel, visual, dialogue, subtitle, narration)
* a short-form previs script with timecoded voice-over
* market-localised one-liners for PH / TW / EU
"""

from __future__ import annotations

from src.agents.base import Agent, AgentContext
from src.knowledge.markets import get_profile
from src.schemas import Cut, DiscoveryOutput, Market, Panel, ScriptBeat, VideoOutput, WriterOutput
from src.utils.text import choose, clip, dedupe, pick_modifier

PANEL_LAYOUTS = (
    "full-width 3:4 panel, 8% gutter, caption top-left",
    "two-row split (40/60), wide establishing row above detail row",
    "wide letterbox panel with a 14% caption band at the bottom",
    "full-bleed closing panel, 12% bottom gutter for the platform UI",
)

BEAT_LABELS = ("hook", "build", "turn", "payoff", "loop")


def _group_cuts(cuts: list[Cut]) -> list[list[Cut]]:
    """Split the cut list into four narrative groups (webtoon panels)."""
    if len(cuts) < 4:
        return [[c] for c in cuts]
    first = cuts[:1]
    second = cuts[1 : max(2, len(cuts) // 3)]
    third = cuts[max(2, len(cuts) // 3) : max(3, (2 * len(cuts)) // 3)]
    fourth = cuts[max(3, (2 * len(cuts)) // 3) :]
    groups = [first, second, third, fourth]
    # Never return an empty panel.
    return [group if group else [cuts[-1]] for group in groups]


class WriterAgent(Agent):
    name = "writer"
    persona = "30-year Global Storyteller"
    stage = "4-cut webtoon + short-form previs script"

    def run(self, ctx: AgentContext) -> WriterOutput:
        discovery: DiscoveryOutput = ctx.get("discovery")  # type: ignore[assignment]
        video: VideoOutput = ctx.get("video")  # type: ignore[assignment]
        ontology = discovery.ontology
        total = video.total_runtime_sec
        time_mod = pick_modifier(ctx.memo, "time")
        company = pick_modifier(ctx.memo, "company")

        groups = _group_cuts(video.cuts)
        panels = [self._panel(i, group, ctx, discovery, total) for i, group in enumerate(groups, start=1)]

        script = self._script(ctx, discovery, video, total)
        localisation = self._localisation(ctx, discovery)

        subject = "a person" if not company else f"someone {company.label_en}"
        emotion_phrase = ontology.universal_emotion.split("—")[-1].strip().rstrip(".")
        logline = (
            f"{subject} turns {clip(ontology.core_object, 40)} into a small ceremony in "
            f"{ctx.category.label_en} — the story is not the object but {emotion_phrase}."
        )
        story_core = (
            f"Scene = {ctx.category.label_en}. Object = {ontology.core_object}. "
            f"Want = to be seen doing an ordinary thing well. Obstacle = {clip(ontology.tension, 90)}. "
            f"Payoff = {clip(ontology.payoff, 70)}."
        )

        summary_en = (
            f"Four panels, one loop: curiosity (cut 1) → recognition (panels 2–3) → satisfaction (panel 4). "
            f"Dialogue stays under 8 words per panel so the same text survives dubbing and subtitles."
        )
        summary_ko = (
            f"4컷 + 루프 구조: 호기심(1컷) → 공감(2~3컷) → 만족(4컷). "
            f"대사는 패널당 8단어 이하로 묶어 더빙·자막에서도 살아남게 설계."
        )

        return WriterOutput(
            summary_en=summary_en,
            summary_ko=summary_ko,
            logline=logline,
            story_core=story_core,
            emotional_arc=[
                "curiosity — an object seen too close to name",
                "recognition — 'I have done this exact thing'",
                "tenderness — the scene is smaller than it looks",
                "satisfaction — the payoff is ordinary and complete",
            ],
            webtoon_panels=panels,
            shortform_script=script,
            localisation_notes=localisation,
            continuity_notes=[
                f"Keep {ontology.core_object} in the same position relative to the light across all panels.",
                "One wardrobe change maximum; the same jacket sells continuity between panels 2 and 4.",
                "Panel 3 needs one element the viewer has not seen yet — a second cup, a queue, a clock.",
                "Do not add props that were not in the photo; the legal checklist assumes the frame is honest.",
                "If shooting over two days, re-shoot the hero insert on day two for grade continuity.",
            ],
            do_not_say=[
                "No idol, celebrity or franchise names, likenesses or choreography.",
                "No price, discount or 'cheapest in Korea' claim unless it is visible in the photo.",
                "No health, diet, immunity or 'clean eating' claims.",
                "No 'authentic Korea' authority claim — the narrator is an observer, not a spokesperson.",
                "No invented statistics ('9 out of 10 Koreans…').",
            ],
        )

    # -- panels ------------------------------------------------------------
    def _panel(
        self,
        index: int,
        group: list[Cut],
        ctx: AgentContext,
        discovery: DiscoveryOutput,
        total: float,
    ) -> Panel:
        ontology = discovery.ontology
        time_mod = pick_modifier(ctx.memo, "time")
        profile_lines = {
            market.value: get_profile(market.value).phrase_samples for market in ctx.markets
        }
        first_market = ctx.markets[0].value if ctx.markets else "EU"
        lines = profile_lines.get(first_market, get_profile("EU").phrase_samples)

        dialogue_key = {1: "hook", 2: "wonder", 3: "turn", 4: "close"}.get(index, "close")
        if index == 3:
            dialogue_key = "value"
        dialogue = lines.get(dialogue_key, "")

        visual_bits = [
            f"{c.shot_size} · {c.angle_composition} · {c.camera_move}" for c in group
        ]
        action = group[len(group) // 2].subject_action
        visual = f"{'; '.join(visual_bits)}. Action: {action}."

        subtitle_map = {
            1: f"{ctx.category.label_en} — {clip(time_mod.label_en if time_mod else 'one ordinary day', 20)}.",
            2: f"Step one: {clip(ontology.core_object, 40)}.",
            3: f"Then the part nobody films: {ontology.tension}.",
            4: f"{ontology.payoff}",
        }
        narration_map = {
            1: f"Nobody films this part. That is why it is worth filming.",
            2: f"{clip(ontology.cultural_point, 96)}",
            3: f"And then the detail that makes it Korean: {clip(ontology.tension, 70)}",
            4: f"Same day, same light. Nothing special — which is the point.",
        }

        return Panel(
            cut_no=group[0].cut_no,
            panel_index=index,
            layout=PANEL_LAYOUTS[index - 1],
            visual_description=visual,
            dialogue=dialogue,
            subtitle_en=subtitle_map[index],
            narration=narration_map[index],
            sound_fx=group[0].audio_sfx,
        )

    # -- short-form script -------------------------------------------------
    def _script(
        self,
        ctx: AgentContext,
        discovery: DiscoveryOutput,
        video: VideoOutput,
        total: float,
    ) -> list[ScriptBeat]:
        hook = discovery.hook_window_sec
        marks = [
            0.0,
            hook,
            round(total * 0.42, 1),
            round(total * 0.68, 1),
            round(total * 0.88, 1),
            total,
        ]
        vo = [
            f"Look at this. {discovery.ontology.core_object}. That's it. That's the whole thing.",
            f"{clip(discovery.ontology.cultural_point, 110)}",
            f"Here's what nobody explains: {clip(discovery.ontology.tension, 96)}",
            f"And then — {clip(discovery.ontology.payoff, 80)}",
            "One photo. One night. That's the whole story.",
        ]
        captions = [
            f"{discovery.scene_category_ko} · {ctx.category.label_en}",
            "the object",
            "the detail",
            "the payoff",
            "loop",
        ]
        beats: list[ScriptBeat] = []
        for index, label in enumerate(BEAT_LABELS):
            localized = {
                market.value: get_profile(market.value).phrase_samples.get(
                    {"hook": "hook", "build": "wonder", "turn": "value", "payoff": "appetite", "loop": "invite"}[label],
                    "",
                )
                for market in ctx.markets
            }
            beats.append(
                ScriptBeat(
                    beat=label,
                    t_start=marks[index],
                    t_end=marks[index + 1],
                    voiceover=vo[index],
                    on_screen_caption=captions[index],
                    localized_lines=localized,
                )
            )
        return beats

    # -- localisation ------------------------------------------------------
    def _localisation(self, ctx: AgentContext, discovery: DiscoveryOutput) -> dict[str, list[str]]:
        out: dict[str, list[str]] = {}
        for market in ctx.markets:
            profile = get_profile(market.value)
            phrases = profile.phrase_samples
            notes = [
                f"Caption language: {profile.language}.",
                f"Voice: {profile.caption_style}",
                f"Open with '{phrases['hook']}' and close with '{phrases['close']}' — both survive a re-shoot.",
                f"Publish-first platforms: {', '.join(profile.platforms[:3])}.",
            ]
            if market is Market.TW:
                notes.append("Never ship simplified characters; run a 繁體 check before export.")
            if market is Market.EU:
                notes.append("Metric units only; disclose any paid partnership above the fold.")
            if market is Market.PH:
                notes.append("Keep one Taglish line in the first caption — it signals local, not translated.")
            out[market.value] = dedupe(notes)
        return out
