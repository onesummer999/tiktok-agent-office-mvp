"""Viral *structure* archetypes, abstracted.

These are pattern skeletons (how a 100k+ view short is assembled), not copies of
any creator's video. Only the structure is borrowed; footage, audio, fonts,
faces and choreography are never reused — the Legal-Security agent enforces that
distinction in every report.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Pattern:
    pattern_id: str
    name: str
    view_band: str
    structure: tuple[str, ...]
    borrowed_element: str
    why_it_travels: str
    guardrail: str
    fits_load: tuple[str, ...] = ("low", "medium", "high")
    signature_keys: tuple[str, ...] = ()


PATTERNS: tuple[Pattern, ...] = (
    Pattern(
        pattern_id="micro-mystery",
        name="0.3s Macro Mystery",
        view_band="1m+",
        structure=(
            "0.0-0.3s: extreme close-up of an unidentifiable surface, no context",
            "0.3-0.6s: camera pulls back two steps; the object becomes a place",
            "0.6-0.9s: a hand enters and does one reversible action",
            "0.9-1.2s: the action's result is shown before the explanation",
            "1.2s+: captions catch up with what the eye already understood",
        ),
        borrowed_element="the delayed-context reveal order (macro → context → explanation)",
        why_it_travels="No language is needed in the first second: the eye asks 'what is that?' before the brain asks 'what does it say?'",
        guardrail="The mystery must resolve to the real object in the photo; never stage a prop that is not there.",
        fits_load=("low", "medium"),
        signature_keys=("macro", "reveal"),
    ),
    Pattern(
        pattern_id="pov-entry",
        name="POV Door-Open",
        view_band="500k+",
        structure=(
            "0.0-0.3s: camera at chest height moving toward a threshold (door, curtain, turnstile)",
            "0.3-0.6s: threshold crossed; sound changes before the image settles",
            "0.6-0.9s: first-person glance down at hands or tray",
            "0.9-1.2s: glance up to the room's main light source",
            "1.2s+: the space is established without a single wide shot",
        ),
        borrowed_element="the first-person threshold crossing as the entry hook",
        why_it_travels="Viewers feel they entered the place themselves, which converts a location into an experience.",
        guardrail="Do not film strangers head-on during the entry; keep the threshold empty or consented.",
        fits_load=("medium", "high"),
        signature_keys=("pov", "entry"),
    ),
    Pattern(
        pattern_id="paradox-claim",
        name="Paradox Claim",
        view_band="1m+",
        structure=(
            "0.0-0.3s: on-screen claim that contradicts the image seen so far",
            "0.3-0.6s: the contradiction is held, not explained",
            "0.6-0.9s: one physical detail proves the claim",
            "0.9-1.2s: the price / time / count appears next to the detail",
            "1.2s+: the viewer re-reads the first frame with new meaning",
        ),
        borrowed_element="claim-first editing where the caption leads and the image proves",
        why_it_travels="A number-based paradox survives translation: 'this cost less than a bus ticket' works in any language.",
        guardrail="Every number must come from the input or be clearly marked as an estimate — no invented prices.",
        fits_load=("medium", "high"),
        signature_keys=("claim", "number"),
    ),
    Pattern(
        pattern_id="sound-first",
        name="Sound-First ASMR",
        view_band="500k+",
        structure=(
            "0.0-0.3s: black or near-black frame with a single loud diegetic sound",
            "0.3-0.6s: image cuts in two frames after the sound, already mid-action",
            "0.6-0.9s: second sound layer joins (ambience, room tone)",
            "0.9-1.2s: the sound's source is finally shown in close-up",
            "1.2s+: rhythm is set by the sounds, not by music",
        ),
        borrowed_element="audio-led cold open with a delayed visual",
        why_it_travels="Sound is pre-verbal: sizzle, steam, a coin drop or a door chime needs no subtitles.",
        guardrail="Only record sound on location; never add a stock sound that misrepresents the place.",
        fits_load=("low", "medium"),
        signature_keys=("sound", "asmr"),
    ),
    Pattern(
        pattern_id="before-after",
        name="Before / After Hard Cut",
        view_band="500k+",
        structure=(
            "0.0-0.3s: the 'before' state held for exactly one beat",
            "0.3-0.6s: hard cut on the action, no transition",
            "0.6-0.9s: the 'after' state, framed identically",
            "0.9-1.2s: a small imperfection in the 'after' proves it is real",
            "1.2s+: reverse angle shows the cost of the change",
        ),
        borrowed_element="identical-framing transformation cut",
        why_it_travels="Transformation is the most portable story shape: the viewer needs no context to feel the change.",
        guardrail="The before and after must be the same place and the same day, or the caption must say otherwise.",
        fits_load=("low", "medium", "high"),
        signature_keys=("transformation",),
    ),
    Pattern(
        pattern_id="ritual-countdown",
        name="Three-Beat Ritual",
        view_band="100k+",
        structure=(
            "0.0-0.3s: hand enters frame and starts step one of a known ritual",
            "0.3-0.6s: step two is skipped forward with a speed ramp",
            "0.6-0.9s: step three is slowed down for the payoff",
            "0.9-1.2s: the completed object is presented to camera",
            "1.2s+: the caption names the ritual in three words",
        ),
        borrowed_element="the 3-step compressed ritual with one slowed payoff",
        why_it_travels="Procedural videos are satisfying across cultures and need almost no dialogue.",
        guardrail="No step may imply a health, safety or efficacy claim.",
        fits_load=("medium", "high"),
        signature_keys=("ritual", "process"),
    ),
    Pattern(
        pattern_id="solo-crowd",
        name="Solo in the Crowd",
        view_band="1m+",
        structure=(
            "0.0-0.3s: dense wide shot, one person's detail isolated by focus",
            "0.3-0.6s: the crowd moves; the subject does not",
            "0.6-0.9s: close-up of the subject's single action (eating, waiting, reading)",
            "0.9-1.2s: pull back — the crowd has changed, subject has not",
            "1.2s+: the caption states the social observation in one line",
        ),
        borrowed_element="focus-isolation of one person inside a crowd",
        why_it_travels="Loneliness-with-dignity is a Gen-Z global theme, and the crowd supplies free production value.",
        guardrail="No identifiable stranger's face; the subject must consent in writing.",
        fits_load=("medium", "high"),
        signature_keys=("solo", "crowd"),
    ),
    Pattern(
        pattern_id="clock-strike",
        name="Timestamp Tension",
        view_band="500k+",
        structure=(
            "0.0-0.3s: a clock or phone time stamp fills the frame (02:47)",
            "0.3-0.6s: cut to the action already in progress",
            "0.6-0.9s: a second time reference appears (opening hours, last train)",
            "0.9-1.2s: the deadline is stated as text, not voice",
            "1.2s+: the clock returns at the end, one minute later",
        ),
        borrowed_element="time-stamp as the tension device",
        why_it_travels="A clock is a universal stake: the viewer immediately asks 'will they make it?'",
        guardrail="Blur the actual date/device identifiers if they reveal the poster's routine.",
        fits_load=("low", "medium", "high"),
        signature_keys=("time", "night"),
    ),
)

PATTERN_BY_ID: dict[str, Pattern] = {p.pattern_id: p for p in PATTERNS}


def pattern_for_key(key: str) -> Pattern:
    for pattern in PATTERNS:
        if key in pattern.signature_keys:
            return pattern
    return PATTERNS[0]
