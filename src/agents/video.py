"""Agent 2 — the 10-year TikTok director.

Converts the ontology and hook timeline into a shootable, cut-by-cut directing
sheet: exact runtime, per-cut camera grammar, edit rhythm and audio. The cuts
always sum to the total runtime, to 0.1 s.
"""

from __future__ import annotations

from src.agents.base import Agent, AgentContext
from src.schemas import Cut, DiscoveryOutput, VideoOutput
from src.utils.text import choose, clip, pick_modifier

RUNTIME_CHOICES: dict[str, tuple[int, ...]] = {
    "low": (15, 18),
    "medium": (21, 24),
    "high": (30, 33),
}

# Cut-duration proportions per narrative load. Normalised at runtime.
PROPORTIONS: dict[str, tuple[float, ...]] = {
    "low": (0.08, 0.14, 0.16, 0.17, 0.15, 0.15, 0.15),
    "medium": (0.06, 0.12, 0.14, 0.16, 0.16, 0.16, 0.12, 0.08),
    "high": (0.05, 0.11, 0.13, 0.15, 0.15, 0.14, 0.11, 0.10, 0.06),
}

ROLE_PLANS: dict[str, list[str]] = {
    "low": ["hook", "establish", "detail", "process", "reaction", "payoff", "loop"],
    "medium": ["hook", "establish", "detail", "process", "pov", "reaction", "payoff", "loop"],
    "high": ["hook", "establish", "detail", "process", "pov", "detail2", "turn", "payoff", "loop"],
}

BPM_CHOICES: dict[str, tuple[int, ...]] = {
    "low": (84, 88, 92),
    "medium": (96, 100, 104),
    "high": (110, 116, 120),
}

SHOT_SIZES: dict[str, tuple[str, ...]] = {
    "hook": ("ECU", "macro insert"),
    "establish": ("MS", "wide-medium"),
    "detail": ("CU", "insert"),
    "process": ("MCU", "over-the-shoulder"),
    "pov": ("POV / CU hands", "POV / MCU"),
    "detail2": ("ECU insert", "CU"),
    "turn": ("MS", "low-angle MS"),
    "reaction": ("CU", "MCU"),
    "payoff": ("top-down CU", "MS"),
    "loop": ("WS", "ECU match frame"),
}

CAMERA_MOVES: dict[str, tuple[str, ...]] = {
    "hook": ("snap zoom 1.4× then lock", "micro push-in 1.15×", "static macro with a 2-frame settle"),
    "establish": ("tilt up 30° from hands", "slow zoom-out 1.25× → 1.0×", "lateral truck 40 cm at table height"),
    "detail": ("rack focus foreground → object", "slow zoom 1.0× → 1.3×", "tilt down 40° to the insert"),
    "process": ("handheld drift 5 cm, 90° arc", "locked-off with hands entering frame", "whip pan 120° then lock"),
    "pov": ("POV shift: eye-level → table-level", "POV tilt down 35°", "POV with a 10° roll as the body leans"),
    "detail2": ("macro rack focus with 1.2× push", "static top-down, 5% zoom"),
    "turn": ("tilt down 20° then hold", "slow pull-back revealing the second subject", "static, let the action leave frame"),
    "reaction": ("slow push-in 1.1×", "locked-off, subject stays 0.3 s after action"),
    "payoff": ("pull-back 2 steps + tilt down", "slow orbit 30° around the object", "top-down static, final 0.4 s hold"),
    "loop": ("match cut to frame 1", "pull-back to the opening frame size", "static wide, no movement"),
}

ANGLES: dict[str, tuple[str, ...]] = {
    "hook": ("centre-weighted, object fills 70% of frame", "centre-locked, 9:16 safe area respected", "off-centre left, dead space right for captions"),
    "establish": ("rule of thirds, left third anchored", "symmetrical, door or window centred", "wide with headroom reduced to 8%"),
    "detail": ("45° top-down", "eye-level macro, 30 cm", "low 15° so the surface catches light"),
    "process": ("over-the-shoulder 55°", "profile, hands central", "high 60° looking down at the work surface"),
    "pov": ("first-person, lens 30 cm from hands", "POV with horizon at upper third", "camera at chest height, looking down 25°"),
    "detail2": ("centred and symmetrical", "two-thirds fill, texture across frame"),
    "turn": ("negative space right, subject left", "low-angle, background compressed"),
    "reaction": ("eye-level, single subject", "three-quarter profile, 50 cm"),
    "payoff": ("top-down symmetrical, plate centred", "wide symmetrical, subject on lower third", "backlit, rim light on the object"),
    "loop": ("same framing as cut 1", "wide symmetrical, no subject", "centred, empty frame"),
}

TRANSITIONS: dict[str, tuple[str, ...]] = {
    "hook": ("hard cut, 0 frames", "cut in from black, 2 frames"),
    "establish": ("hard cut on movement", "J-cut: audio 3 frames early"),
    "detail": ("match cut on action", "cut on action peak", "hard cut, no dissolve"),
    "process": ("speed ramp 1.0× → 1.6× into the cut", "J-cut, ambience leads", "cut on the third beat"),
    "pov": ("whip pan 120° then lock", "cut on the head turn", "hard cut with 1-frame flash"),
    "detail2": ("half-beat cut (off-grid)", "cut on light change"),
    "turn": ("hard cut after 0.2 s of silence", "cut on the moment the action stops"),
    "reaction": ("soft hard cut, no dissolve", "cut 2 frames after the blink"),
    "payoff": ("hold, then hard cut to the loop frame", "match cut to the opening size"),
    "loop": ("match cut to cut 1 (seamless loop)", "cut to black on the last beat"),
}

RHYTHMS: dict[str, tuple[str, ...]] = {
    "hook": ("first drum hit at 0.0 s; no fade-in", "cut lands on the downbeat", "no music for 0.6 s, sound only"),
    "establish": ("one cut per bar", "cut on beat 2", "hold two beats"),
    "detail": ("cut on beat 3", "cut on the off-beat for tension", "one beat, no hold"),
    "process": ("speed ramp across two beats", "cut per half-bar", "rhythm follows hand movement, not music"),
    "pov": ("cut on the head-turn accent", "one cut per bar, lens stays wide"),
    "detail2": ("half-beat insert", "one beat, then cut on the next phrase"),
    "turn": ("drop the music here; room tone only", "silence 0.2 s before the cut"),
    "reaction": ("music returns on the cut", "hold through one full bar"),
    "payoff": ("last cut lands on the final beat", "hold 0.4 s after the beat, no music tail"),
    "loop": ("end frame matches frame 1 within 2 px", "cut on the last beat for a seamless loop"),
}

AUDIO_BY_CATEGORY: dict[str, tuple[str, ...]] = {
    "convenience_store": ("steam hiss", "microwave beep", "door chime", "plastic lid click"),
    "street_food": ("oil sizzle", "ladle against steel", "paper cup set down", "crowd murmur"),
    "late_night_study": ("page turn", "timer click", "chair wheel", "fluorescent hum"),
    "transit": ("door chime", "rail rumble", "announcement muffled", "footsteps on tile"),
    "apartment_life": ("washing machine spin", "drying rack creak", "key in door", "neighbour footsteps"),
    "cafe_study": ("espresso machine", "ice in glass", "laptop lid close", "low chatter"),
    "traditional_market": ("knife on block", "plastic bag rustle", "vendor call (unintelligible)", "scale click"),
    "hanriver_park": ("wind across the mic", "delivery bag set down", "distant bicycle bell", "river ambience"),
    "campus": ("crowd walla", "tray on rail", "stage soundcheck", "door swing"),
    "home_food": ("rice cooker click", "fridge door seal", "chopstick on ceramic", "gas range ignition"),
    "karaoke_pcbang": ("muffled singing through wall", "coin drop", "keyboard clatter", "mouse click"),
    "photo_booth": ("shutter countdown beep", "printer whir", "curtain rings", "marker cap click"),
    "delivery_solo": ("doorbell", "container lid peel", "sauce pour", "bag rustle"),
    "work_shift": ("POS beep", "time clock stamp", "microwave ping", "uniform zipper"),
    "everyday_detail": ("room tone", "single footsteps", "distant traffic", "a door closing"),
}

DEFAULT_AUDIO = AUDIO_BY_CATEGORY["everyday_detail"]


def _durations(total: float, load: str, hook_window: float | None = None) -> list[float]:
    """Scale proportions to the runtime; the opening cut matches the hook window."""
    weights = PROPORTIONS[load]
    if hook_window and 0.6 <= hook_window < total - 1.0:
        remainder = total - hook_window
        tail_weights = weights[1:]
        scaled = [remainder * w / sum(tail_weights) for w in tail_weights]
        rounded = [round(value, 1) for value in scaled[:-1]]
        tail = round(remainder - sum(rounded), 1)
        if tail < 0.5:
            longest = max(range(len(rounded)), key=lambda i: rounded[i])
            rounded[longest] = round(rounded[longest] - (0.5 - tail), 1)
            tail = round(remainder - sum(rounded), 1)
        return [round(hook_window, 1)] + rounded + [tail]

    raw = [total * w for w in weights]
    rounded = [round(value, 1) for value in raw[:-1]]
    tail = round(total - sum(rounded), 1)
    if tail < 0.5:  # shift 0.2 s from the longest cut into the tail
        longest = max(range(len(rounded)), key=lambda i: rounded[i])
        shift = 0.5 - tail
        rounded[longest] = round(rounded[longest] - shift, 1)
        tail = round(total - sum(rounded), 1)
    return rounded + [tail]


class VideoAgent(Agent):
    name = "video"
    persona = "10-year TikTok Director"
    stage = "runtime decision + directing sheet"

    def run(self, ctx: AgentContext) -> VideoOutput:
        discovery: DiscoveryOutput = ctx.get("discovery")  # type: ignore[assignment]
        load = discovery.narrative_load
        runtime = float(choose(RUNTIME_CHOICES[load], ctx.seed, "runtime"))
        roles = ROLE_PLANS[load]
        durations = _durations(runtime, load, discovery.hook_window_sec)
        bpm = choose(BPM_CHOICES[load], ctx.seed, "bpm")
        audio_pool = AUDIO_BY_CATEGORY.get(ctx.category.key, DEFAULT_AUDIO)
        time_mod = pick_modifier(ctx.memo, "time")

        cuts: list[Cut] = []
        cursor = 0.0
        for index, (role, duration) in enumerate(zip(roles, durations), start=1):
            cut = self._build_cut(
                index=index,
                role=role,
                start=cursor,
                duration=duration,
                ctx=ctx,
                discovery=discovery,
                bpm=bpm,
                audio_pool=audio_pool,
                time_label=time_mod.label_en if time_mod else "",
            )
            cuts.append(cut)
            cursor = round(cursor + duration, 1)

        total = round(sum(c.duration_sec for c in cuts), 1)
        rhythm_map = [
            f"{c.t_start:05.2f}–{c.t_end:05.2f}s · cut {c.cut_no} ({c.shot_size}, {c.duration_sec:.1f}s) · "
            f"{c.transition} · {c.edit_rhythm}"
            for c in cuts
        ]

        hook_window = discovery.hook_window_sec
        summary_en = (
            f"{total:g} s, {len(cuts)} cuts, {bpm} BPM, 9:16 — the {hook_window:g} s hook is split into "
            f"{len(discovery.hook_timeline)} × 0.3 s beats, then the ritual runs on {load} pacing and ends on a "
            f"loop-ready frame."
        )
        summary_ko = (
            f"총 {total:g}초·{len(cuts)}컷·{bpm}BPM·9:16. {hook_window:g}초 훅을 0.3초 단위 "
            f"{len(discovery.hook_timeline)}비트로 쪼개고, 본편은 {load} 페이싱으로 끝에서 첫 프레임과 맞물립니다."
        )

        return VideoOutput(
            summary_en=summary_en,
            summary_ko=summary_ko,
            total_runtime_sec=total,
            fps=30,
            aspect_ratio="9:16",
            beat_sync_bpm=bpm,
            runtime_rationale=(
                f"Narrative load '{load}' + {len(discovery.hook_timeline)} hook beats → {total:g} s. "
                f"That leaves {hook_window:g} s for the hook, "
                f"{sum(d for d in durations[1:-1]):.1f} s for the body and {durations[-1]:.1f} s for a "
                f"closing frame that matches the opener for a seamless loop. Shorter cuts lose the payoff; "
                f"longer ones ask a first-time viewer to wait."
            ),
            cuts=cuts,
            editing_rhythm_map=rhythm_map,
            camera_grammar=[
                "Every cut must change shot size or camera axis — never both at once.",
                "Tilt and POV shifts carry the discovery; zooms are reserved for the payoff.",
                "Hands are the lead actor; faces stay optional and consented.",
                "Keep the light source motivated on screen so the grade needs no rescue.",
                "Vertical safe areas: 8% top for captions, 12% bottom for platform UI.",
            ],
            equipment_min=[
                "smartphone with 4K/30 and OIS (or any recent device)",
                "mini tripod + clamp for table-level shots",
                "clip-on lavalier or shotgun mic for diegetic sound",
                "foldable bounce card (A5) for windowless interiors",
                "small LED panel for late-night interiors, 3200–4000 K",
            ],
            shooting_checklist=[
                *ctx.category.capture_hints,
                "Record 10 s of room tone before the first take — it is the cheapest authenticity.",
                "Lock exposure and white balance per setup; do not let auto-exposure hunt during tilts.",
                "Shoot one vertical master and one horizontal master for OSMU reuse.",
                "Clear the frame of mail, name tags, phone screens and store logos before rolling.",
                "Get written consent for any identifiable face or private interior.",
            ],
        )

    # -- helpers -----------------------------------------------------------
    def _build_cut(
        self,
        *,
        index: int,
        role: str,
        start: float,
        duration: float,
        ctx: AgentContext,
        discovery: DiscoveryOutput,
        bpm: int,
        audio_pool: tuple[str, ...],
        time_label: str,
    ) -> Cut:
        core = discovery.ontology.core_object
        cultural = discovery.ontology.cultural_point
        payoff = discovery.ontology.payoff
        place_short = ctx.category.label_en

        action_map = {
            "hook": f"the first frame already contains {core}; no establishing shot, no logo",
            "establish": f"the room around {core} reads in one move — {place_short} without a signboard",
            "detail": f"insert that proves the payoff: {payoff}",
            "process": f"one ritual step of {place_short}, hands only, no face needed",
            "pov": "hands enter and interact; the viewer's body replaces the subject's",
            "detail2": "a texture or prop detail that only locals would notice",
            "turn": "the small unexpected detail that reframes the scene",
            "reaction": "one beat of stillness after the action — the emotion lands here",
            "payoff": f"the completed state: {payoff}",
            "loop": "the place without the subject, framed like cut 1",
        }
        text_map = {
            "hook": f"{time_label.upper() + ' · ' if time_label else ''}{place_short.upper()}",
            "establish": clip(cultural, 42).upper(),
            "detail": "THE DETAIL THAT MATTERS",
            "process": "ONE STEP AT A TIME",
            "pov": "YOU ARE HERE",
            "detail2": "LOOK CLOSER",
            "turn": "WAIT FOR IT",
            "reaction": "",
            "payoff": clip(payoff, 38).upper(),
            "loop": "",
        }
        note_map = {
            "hook": "Shoot 5 takes with 3 different first frames; pick the one that is unreadable for 0.3 s.",
            "establish": "Do not pan to reveal — tilt or step back. A pan reads as a real-estate video.",
            "detail": "Get the macro before the room gets messy; this is the thumbnail frame.",
            "process": "Keep hands dry and nails clean; viewers notice.",
            "pov": "Cheat the lens height 10 cm lower than feels natural — it sells first-person.",
            "detail2": "This is the OSMU card-news image; shoot it square-safe.",
            "turn": "Cover the turn with two angles; you will not know which one lands until the edit.",
            "reaction": "Hold 0.5 s longer than comfortable; that is where the loop tension lives.",
            "payoff": "Backlight the payoff if possible — steam, dust and sauce all read better rim-lit.",
            "loop": "Match the final frame to cut 1 within 2 px if you want a seamless loop.",
        }

        return Cut(
            cut_no=index,
            t_start=round(start, 2),
            t_end=round(start + duration, 2),
            duration_sec=round(duration, 1),
            shot_size=choose(SHOT_SIZES.get(role, ("MS",)), ctx.seed, f"shot-{index}"),
            camera_move=choose(CAMERA_MOVES.get(role, ("static",)), ctx.seed, f"move-{index}"),
            angle_composition=choose(ANGLES.get(role, ("centre-weighted",)), ctx.seed, f"angle-{index}"),
            subject_action=action_map.get(role, "carry the beat"),
            transition=choose(TRANSITIONS.get(role, ("hard cut",)), ctx.seed, f"trans-{index}"),
            edit_rhythm=choose(RHYTHMS.get(role, ("one cut per bar",)), ctx.seed, f"rhythm-{index}-{bpm}"),
            audio_sfx=choose(audio_pool, ctx.seed, f"audio-{index}"),
            on_screen_text=text_map.get(role, ""),
            director_note=note_map.get(role, "Keep it honest to the place."),
        )
