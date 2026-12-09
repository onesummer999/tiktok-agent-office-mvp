"""Agent 1 — the 0.3-second ontology analyst.

Turns `(photo measurements + memo words)` into a scene ontology: which Korean
cultural point the image actually carries, which reference *structure* to borrow,
which global curiosity keywords it unlocks, and how the first 1.2–1.5 seconds
should be cut in 0.3-second slices.
"""

from __future__ import annotations

from src.agents.base import Agent, AgentContext
from src.knowledge.cultural_points import ANCHOR_KO, CATEGORIES, Category, DEFAULT_CATEGORY
from src.utils.security import detect_ip_terms as _ip_terms
from src.knowledge.markets import get_profile
from src.knowledge.viral_patterns import PATTERNS, Pattern
from src.schemas import (
    CuriosityKeyword,
    DiscoveryOutput,
    HookBeat,
    Market,
    Ontology,
    ReferencePattern,
)
from src.utils.text import choose, choose_many, clip, detect_modifiers, pick_modifier, stable_seed

#: Per-pattern hook scripts, one entry per 0.3 s slice.
#: {obj} = core object, {place} = cultural point short form, {payoff} = payoff.
HOOK_SCRIPTS: dict[str, tuple[tuple[str, str, str, str], ...]] = {
    "micro-mystery": (
        ("ECU fills 70% of frame with an unreadable texture of {obj}; no context in shot", "neutral → intrigued", "What am I looking at?", "hard cut, 0 frames"),
        ("pull-back 2 steps: the texture resolves into {obj} inside the scene", "intrigued → oriented", "Oh — it's that place", "whip from macro to mid"),
        ("a hand enters frame and performs one irreversible action on {obj}", "oriented → invested", "Will it work?", "cut on the action start"),
        ("the result is shown before any caption explains it", "invested → satisfied", "Wait, that's it?", "J-cut: sound leads image"),
        ("wide frame reveals the room around {obj}", "satisfied → curious again", "Who else is here?", "slow tilt up, no fade"),
    ),
    "pov-entry": (
        ("camera at chest height moves toward the threshold of {place}", "curious → anticipatory", "Where am I going?", "handheld push, no cut"),
        ("threshold crossed; room tone changes before the image settles", "anticipatory → immersed", "I'm inside now", "audio-first cut"),
        ("first-person glance down at hands holding {obj}", "immersed → intimate", "This is my hand", "tilt down 25°"),
        ("glance up to the main light source; the space reads in one frame", "intimate → oriented", "So this is the place", "tilt up 35°"),
        ("a small action completes the entry: sitting, ordering, opening", "oriented → settled", "Now what happens?", "static hold, 0.4 s"),
    ),
    "paradox-claim": (
        ("on-screen claim contradicts the frame: {claim}", "sceptical → hooked", "That can't be right", "hard cut on text pop"),
        ("the contradiction is held; nothing is explained for one beat", "hooked → impatient", "Prove it", "static, no movement"),
        ("one physical detail proves the claim: the lid, the count, the steam", "impatient → convinced", "There it is", "snap zoom 1.4×"),
        ("the detail is held next to the claim, never explained in voice", "convinced → amused", "Okay, that's real", "cut on the detail"),
        ("re-frame the first image: the paradox is now obvious", "amused → sharing", "I have to send this", "match cut to opening frame"),
    ),
    "sound-first": (
        ("near-black frame; one loud diegetic sound of {obj} hits at frame 1", "startled → attentive", "What made that sound?", "cut out of black"),
        ("image cuts in two frames late, already mid-action on {obj}", "attentive → oriented", "There's the source", "J-cut, 2-frame offset"),
        ("second sound layer joins: room tone, a machine, a street", "oriented → immersed", "Where is this?", "no cut, sound builds"),
        ("the source is finally shown in macro", "immersed → satisfied", "That sound was this", "cut on peak"),
        ("final frame holds the place, not the object", "satisfied → wistful", "I want to be there", "slow fade-less hold"),
    ),
    "before-after": (
        ("the 'before' state of {obj} is held for exactly one beat", "neutral → expectant", "Something will change", "static lock-off"),
        ("hard cut on the action, no transition, same framing", "expectant → surprised", "It's happening", "hard cut, no dissolve"),
        ("the 'after' state appears in identical framing", "surprised → pleased", "That worked", "cut on movement end"),
        ("one small imperfection in the 'after' proves it is real", "pleased → trusting", "This is unstaged", "micro push-in"),
        ("reverse angle shows the cost: the mess, the time, the washing up", "trusting → amused", "Of course", "cut to wide"),
    ),
    "ritual-countdown": (
        ("a hand enters and starts step one of a known ritual with {obj}", "neutral → attentive", "What is being made?", "static macro"),
        ("step two is skipped forward with a speed ramp", "attentive → impatient", "Hurry up", "ramp 1.0× → 2.5×"),
        ("step three is slowed to 0.4× for the payoff of {payoff}", "impatient → absorbed", "This is the good part", "ramp 2.5× → 0.4×"),
        ("the completed object is presented to camera", "absorbed → satisfied", "That's the thing", "cut to top-down"),
        ("caption names the ritual in three words", "satisfied → informed", "Now I know what this is", "hold, caption only"),
    ),
    "solo-crowd": (
        ("dense wide frame; one person's detail isolated by focus against the crowd", "neutral → curious", "Who am I watching?", "static wide, shallow DOF"),
        ("the crowd moves; the subject does not", "curious → sympathetic", "They're alone in this", "handheld drift"),
        ("close-up of the single action with {obj}", "sympathetic → intimate", "I do this too", "cut to CU"),
        ("pull back: the crowd changed, the subject has not", "intimate → reflective", "Nothing changes for them", "pull-back 3 s"),
        ("caption states the social observation in one line", "reflective → sharing", "That's a whole generation", "hold, caption only"),
    ),
    "clock-strike": (
        ("a clock or phone time fills the frame; {obj} is already in motion", "neutral → tense", "What time is it? Why does it matter?", "static macro"),
        ("cut to the action in progress, no establishing shot", "tense → invested", "Will they make it?", "hard cut"),
        ("a second time reference appears: opening hours, last train, closing", "invested → anxious", "The deadline is real", "cut on text"),
        ("the deadline is stated as text, never spoken", "anxious → focused", "Okay, clock's running", "text pop, no zoom"),
        ("the clock returns, one minute later; the outcome is implied", "focused → relieved", "They made it", "match cut to clock"),
    ),
}

PATTERN_FALLBACK = PATTERNS[0]


def classify(memo: str) -> tuple[Category, float, dict[str, float]]:
    """Weighted keyword scoring over the category table."""
    lowered = memo.lower()
    scores: dict[str, float] = {}
    for category in CATEGORIES:
        score = 0.0
        for signal in category.signals:
            if signal.lower() in lowered:
                # Longer signals are more specific ("코인노래방" beats "노래").
                score += 1.0 + min(2.0, len(signal) / 4.0)
        if score:
            scores[category.key] = round(score, 2)
    if not scores:
        return DEFAULT_CATEGORY, 0.42, {}
    ranked = sorted(scores.items(), key=lambda kv: kv[1], reverse=True)
    key, top = ranked[0]
    runner_up = ranked[1][1] if len(ranked) > 1 else 0.0
    margin = (top - runner_up) / max(top, 1.0)
    confidence = min(0.93, 0.5 + min(0.28, top * 0.035) + margin * 0.15)
    return next(c for c in CATEGORIES if c.key == key), round(confidence, 2), scores


def _narrative_load(memo: str, photo, category: Category, modifier_count: int) -> str:
    words = len([w for w in memo.split() if w])
    matched = sum(1 for signal in category.signals if signal.lower() in memo.lower())
    score = 0
    if words >= 10:
        score += 1
    if len(memo) >= 60:
        score += 1
    if matched >= 3:
        score += 1
    if photo.visual_busyness == "high":
        score += 1
    if modifier_count >= 3:
        score += 1
    if any(signal in memo for signal in ("밤", "새벽", "심야", "자정", "야식", "막차")):
        score += 1
    if score <= 1:
        return "low"
    if score <= 3:
        return "medium"
    return "high"


def _pattern_pool(load: str) -> list[Pattern]:
    fits = [p for p in PATTERNS if load in p.fits_load]
    return fits or list(PATTERNS)


class DiscoveryAgent(Agent):
    name = "discovery"
    persona = "0.3s Ontology Analyst"
    stage = "scene ontology + hook timeline"

    def run(self, ctx: AgentContext) -> DiscoveryOutput:
        memo = ctx.memo
        photo = ctx.photo
        category, category_confidence, scores = classify(memo)
        ctx.category = category
        ctx.category_confidence = category_confidence

        modifiers = detect_modifiers(memo)
        time_mod = pick_modifier(memo, "time")
        company = pick_modifier(memo, "company")
        emotion = pick_modifier(memo, "emotion")
        season = pick_modifier(memo, "season")

        load = _narrative_load(memo, photo, category, len(modifiers))
        seed = ctx.seed

        patterns = choose_many(_pattern_pool(load), 2, seed, "patterns")
        if len(patterns) == 1:
            patterns = patterns * 2

        # Core object: prefer an object the memo actually names, in Korean or English.
        lowered = memo.lower()
        korean_hits: list[tuple[int, int, str]] = []
        for word, anchor in ANCHOR_KO.items():
            position = memo.find(word)
            if position >= 0 and any(word in signal for signal in category.signals):
                korean_hits.append((position, -len(word), anchor))
        named_anchors = [a for a in category.anchors if a.lower() in lowered]
        if korean_hits:
            core_object = sorted(korean_hits)[0][2]
        elif named_anchors:
            core_object = named_anchors[0]
        else:
            core_object = choose(category.anchors, seed, "anchor")
        tension = choose(category.tensions, seed, "tension")
        payoff = choose(category.payoffs, seed, "payoff")
        claim = f"'{core_object}' — that's the whole dinner?"

        emotion_line = (
            emotion.visual_implication.split(",")[0].strip()
            if emotion
            else "the quiet competence of getting through an ordinary day"
        )
        market0 = ctx.markets[0].value if ctx.markets else "PH"
        bridge = category.market_angles.get(market0, category.market_angles["EU"])

        ontology = Ontology(
            core_object=core_object,
            cultural_point=category.cultural_point,
            tension=tension,
            payoff=payoff,
            universal_emotion=f"Recognition, not spectacle — {emotion_line}.",
            localisation_bridge=bridge,
        )

        keywords = self._keywords(ctx, category, core_object, time_mod, season)
        hook_timeline, hook_window = self._hook_timeline(patterns[0], core_object, category, payoff, load, claim)
        runtime_range = {"low": (15, 21), "medium": (21, 30), "high": (30, 45)}[load]

        ip_flags = [
            f"'{term}' is idol/celebrity/franchise IP — remove it from visuals, captions and audio before production."
            for term in _ip_terms(memo)
        ]

        scene_read = (
            f"{photo.light_profile} in a {photo.orientation} frame "
            f"({photo.width}×{photo.height}); palette reads {', '.join(photo.color_names[:3])}; "
            f"edge density {photo.edge_density:.2f} ({photo.visual_busyness}). "
            f"{photo.composition_hint}. Memo maps to '{category.label_en}' with confidence {category_confidence:.2f}."
        )

        confidence = min(0.95, max(0.45, category_confidence * 0.62 + photo.light_confidence * 0.2 + 0.18))

        summary_en = (
            f"{category.label_en} read through the '{patterns[0].name}' structure: "
            f"{core_object} carries the hook, the tension is '{clip(tension, 70)}', "
            f"and the {load} narrative load wants {runtime_range[0]}–{runtime_range[1]} s."
        )
        summary_ko = (
            f"'{category.label_ko}' 장면을 '{patterns[0].name}' 구조로 읽음. "
            f"핵심 오브젝트는 {core_object}, 긴장은 '{clip(tension, 40)}', "
            f"서사 밀도는 {load}이라 {runtime_range[0]}~{runtime_range[1]}초를 권장."
        )

        ctx.keywords = [k.keyword for k in keywords]
        return DiscoveryOutput(
            summary_en=summary_en,
            summary_ko=summary_ko,
            scene_category=category.key,
            scene_category_ko=category.label_ko,
            category_confidence=category_confidence,
            scene_read=scene_read,
            ontology=ontology,
            reference_patterns=[
                ReferencePattern(
                    pattern_id=p.pattern_id,
                    name=p.name,
                    view_band=p.view_band,  # type: ignore[arg-type]
                    structure=list(p.structure),
                    borrowed_element=p.borrowed_element,
                    why_it_travels=p.why_it_travels,
                    guardrail=p.guardrail,
                )
                for p in patterns
            ],
            global_curiosity_keywords=keywords,
            hook_timeline=hook_timeline,
            hook_window_sec=hook_window,
            narrative_load=load,  # type: ignore[arg-type]
            suggested_runtime_range=runtime_range,
            ip_flags=ip_flags,
            confidence=round(confidence, 2),
        )

    # -- helpers -----------------------------------------------------------
    def _keywords(
        self,
        ctx: AgentContext,
        category: Category,
        core_object: str,
        time_mod,
        season,
    ) -> list[CuriosityKeyword]:
        out: list[CuriosityKeyword] = []
        for market in ctx.markets:
            profile = get_profile(market.value)
            entries = category.keywords.get(market.value, ())
            for index, (keyword, intent) in enumerate(entries):
                angle = category.market_angles.get(market.value, "")
                hint = choose(category.capture_hints, ctx.seed, f"hint-{market.value}-{index}")
                out.append(
                    CuriosityKeyword(
                        market=market,
                        keyword=keyword,
                        search_intent=intent,
                        why_it_travels=angle,
                        capture_hint=hint,
                    )
                )
            # A time-anchored variant adds a second, more atmospheric search path.
            if time_mod is not None:
                out.append(
                    CuriosityKeyword(
                        market=market,
                        keyword=f"{time_mod.label_en} {core_object} in seoul",
                        search_intent=f"ambience search: what {time_mod.label_en} feels like in Korea",
                        why_it_travels=category.market_angles.get(market.value, ""),
                        capture_hint=f"shoot the {time_mod.visual_implication.split(',')[0]} first; it sets the search mood",
                    )
                )
        return out

    def _hook_timeline(
        self,
        pattern: Pattern,
        core_object: str,
        category: Category,
        payoff: str,
        load: str,
        claim: str = "",
    ) -> tuple[list[HookBeat], float]:
        script = HOOK_SCRIPTS.get(pattern.pattern_id, HOOK_SCRIPTS["micro-mystery"])
        slices = 4 if load == "low" else 5
        beats: list[HookBeat] = []
        for index in range(slices):
            visual, emotion, trigger, transition = script[index]
            beats.append(
                HookBeat(
                    t_start=round(index * 0.3, 2),
                    t_end=round((index + 1) * 0.3, 2),
                    visual_stimulus=visual.format(
                        obj=core_object,
                        place=category.label_en,
                        payoff=payoff,
                        claim=claim,
                    ),
                    emotion_shift=emotion,
                    curiosity_trigger=trigger,
                    transition=transition,
                )
            )
        return beats, round(slices * 0.3, 2)
