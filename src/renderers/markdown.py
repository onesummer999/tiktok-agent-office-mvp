"""Markdown renderer.

The Markdown report is a first-class deliverable (downloadable, diffable, easy to
paste into Notion). It is rendered only from typed fields, so no file path,
session token or raw upload name can appear in it.
"""

from __future__ import annotations

from src.schemas import AnalysisReport


def _cell(value: object) -> str:
    text = "" if value is None else str(value)
    return text.replace("|", "\\|").replace("\n", "<br>").strip()


def _table(headers: list[str], rows: list[list[object]]) -> str:
    if not rows:
        return "_(none)_"
    head = "| " + " | ".join(_cell(h) for h in headers) + " |"
    sep = "| " + " | ".join("---" for _ in headers) + " |"
    body = ["| " + " | ".join(_cell(c) for c in row) + " |" for row in rows]
    return "\n".join([head, sep, *body])


def _bullets(items: list[str], empty: str = "_(none)_") -> str:
    return "\n".join(f"- {item}" for item in items) if items else empty


def render_markdown(report: AnalysisReport) -> str:
    meta = report.meta
    d = report.discovery
    v = report.video
    w = report.writer
    f = report.finance
    ls = report.legal_security
    signals = meta.input.photo

    lines: list[str] = []
    add = lines.append

    add(f"# Previs Report · {d.scene_category_ko} → {d.scene_category.replace('_', ' ')}")
    add("")
    add(
        f"> Photo + memo → 5 sequential agents → short-form conti, 4-cut webtoon, monetisation & security report."
    )
    add("")
    add(
        _table(
            ["Field", "Value"],
            [
                ["Report ID", f"`{meta.report_id}`"],
                ["Created (UTC)", meta.created_at.isoformat(timespec="seconds")],
                ["Markets", ", ".join(m.value for m in meta.markets)],
                ["Purpose", meta.purpose.value],
                ["Engine", f"{meta.engine} (offline, no paid API)"],
                ["Total pipeline time", f"{meta.total_ms} ms"],
                ["LLM cost", f"${meta.llm_cost_usd:.2f}"],
            ],
        )
    )
    add("")

    add("## 0. Input signals")
    add("")
    add(
        _table(
            ["Photo signal", "Value"],
            [
                ["Frame", f"{signals.width}×{signals.height} ({signals.orientation})"],
                ["Light", f"{signals.light_profile} (conf. {signals.light_confidence:.2f})"],
                ["Exposure / contrast / saturation", f"{signals.brightness:.2f} / {signals.contrast:.2f} / {signals.saturation:.2f}"],
                ["Palette", ", ".join(signals.color_names)],
                ["Edge density", f"{signals.edge_density:.2f} ({signals.visual_busyness})"],
                ["Composition", signals.composition_hint],
                ["Metadata", f"EXIF present: {signals.exif_present} · GPS stripped: {signals.gps_stripped}"],
            ],
        )
    )
    add("")
    add(f"**Memo (masked)** — {meta.input.memo_chars} chars, {meta.input.memo_words} words, language `{meta.input.memo_language}`")
    add("")
    add("```text")
    add(meta.input.memo_masked)
    add("```")
    add("")

    # -- 1. Discovery ------------------------------------------------------
    add("## 1. Discovery — 0.3s ontology analyst")
    add("")
    add(f"**KO** {d.summary_ko}")
    add("")
    add(f"**EN** {d.summary_en}")
    add("")
    add(
        _table(
            ["Ontology", "Value"],
            [
                ["Core object", d.ontology.core_object],
                ["Cultural point", d.ontology.cultural_point],
                ["Tension", d.ontology.tension],
                ["Payoff", d.ontology.payoff],
                ["Universal emotion", d.ontology.universal_emotion],
                ["Localisation bridge", d.ontology.localisation_bridge],
            ],
        )
    )
    add("")
    add("**Reference structures (structure only, never footage/audio)**")
    add("")
    add(
        _table(
            ["Pattern", "View band", "Borrowed element", "Guardrail"],
            [[p.name, p.view_band, p.borrowed_element, p.guardrail] for p in d.reference_patterns],
        )
    )
    add("")
    add(f"**Opening timeline — {d.hook_window_sec:g}s in 0.3s slices**")
    add("")
    add(
        _table(
            ["t (s)", "Visual stimulus", "Emotion shift", "Curiosity trigger", "Transition"],
            [
                [f"{b.t_start:.1f}–{b.t_end:.1f}", b.visual_stimulus, b.emotion_shift, b.curiosity_trigger, b.transition]
                for b in d.hook_timeline
            ],
        )
    )
    add("")
    add("**Global curiosity keywords**")
    add("")
    add(
        _table(
            ["Market", "Keyword", "Search intent", "Why it travels"],
            [[k.market.value, k.keyword, k.search_intent, k.why_it_travels] for k in d.global_curiosity_keywords],
        )
    )
    add("")
    if d.ip_flags:
        add("**IP flags — remove before production**")
        add("")
        add(_bullets(d.ip_flags))
        add("")

    # -- 2. Video ----------------------------------------------------------
    add("## 2. Directing sheet — 10-year TikTok director")
    add("")
    add(f"**KO** {v.summary_ko}")
    add("")
    add(f"**EN** {v.summary_en}")
    add("")
    add(
        _table(
            ["Runtime", "Cuts", "Aspect", "FPS", "Beat sync"],
            [[f"{v.total_runtime_sec:g}s", len(v.cuts), v.aspect_ratio, v.fps, f"{v.beat_sync_bpm} BPM"]],
        )
    )
    add("")
    add(f"**Runtime rationale** — {v.runtime_rationale}")
    add("")
    add(
        _table(
            ["#", "Time", "Dur", "Shot", "Camera move", "Angle / composition", "Action", "Transition", "Audio", "On-screen"],
            [
                [
                    c.cut_no,
                    f"{c.t_start:.1f}–{c.t_end:.1f}",
                    f"{c.duration_sec:.1f}s",
                    c.shot_size,
                    c.camera_move,
                    c.angle_composition,
                    c.subject_action,
                    c.transition,
                    c.audio_sfx,
                    c.on_screen_text,
                ]
                for c in v.cuts
            ],
        )
    )
    add("")
    add("**Editing rhythm map**")
    add("")
    add(_bullets(v.editing_rhythm_map))
    add("")
    add("**Camera grammar**")
    add("")
    add(_bullets(v.camera_grammar))
    add("")
    add("**Minimum kit** — " + "; ".join(v.equipment_min))
    add("")
    add("**Shooting checklist**")
    add("")
    add(_bullets(v.shooting_checklist))
    add("")

    # -- 3. Writer ---------------------------------------------------------
    add("## 3. 4-cut webtoon & short-form script — 30-year storyteller")
    add("")
    add(f"**KO** {w.summary_ko}")
    add("")
    add(f"**EN** {w.summary_en}")
    add("")
    add(f"**Logline** — {w.logline}")
    add("")
    add(f"**Story core** — {w.story_core}")
    add("")
    add("**4-cut webtoon**")
    add("")
    add(
        _table(
            ["Panel", "Layout", "Visual", "Dialogue", "Subtitle (EN)", "Narration", "SFX"],
            [
                [p.panel_index, p.layout, p.visual_description, p.dialogue, p.subtitle_en, p.narration, p.sound_fx]
                for p in w.webtoon_panels
            ],
        )
    )
    add("")
    add("**Short-form previs script**")
    add("")
    add(
        _table(
            ["Beat", "Time", "Voice-over", "Caption", "Localised lines"],
            [
                [
                    b.beat,
                    f"{b.t_start:.1f}–{b.t_end:.1f}",
                    b.voiceover,
                    b.on_screen_caption,
                    " · ".join(f"{k}: {val}" for k, val in b.localized_lines.items()),
                ]
                for b in w.shortform_script
            ],
        )
    )
    add("")
    add("**Localisation notes**")
    add("")
    for market, notes in w.localisation_notes.items():
        add(f"- **{market}** — " + " ".join(notes))
    add("")
    add("**Emotional arc** — " + " → ".join(w.emotional_arc))
    add("")
    add("**Continuity notes**")
    add("")
    add(_bullets(w.continuity_notes))
    add("")
    add("**Do not say**")
    add("")
    add(_bullets(w.do_not_say))
    add("")

    # -- 4. Finance --------------------------------------------------------
    add("## 4. Revenue & token strategy")
    add("")
    add(f"**KO** {f.summary_ko}")
    add("")
    add(f"**EN** {f.summary_en}")
    add("")
    add(
        _table(
            ["Point", "What it is"],
            [
                ["Hook point", f.hook_point],
                ["Wow point", f.wow_point],
            ],
        )
    )
    add("")
    add("**OSMU repurposing**")
    add("")
    add(
        _table(
            ["Channel", "Format", "Asset", "Spec", "Reuse of", "Effort", "Reach"],
            [
                [s.channel, s.format, s.asset, s.spec, s.reuse_of, s.effort, f"{s.reach_score}/5"]
                for s in f.osmu
            ],
        )
    )
    add("")
    add("**Monetisation points**")
    add("")
    add(
        _table(
            ["Point", "Mechanism", "Est. band (USD)", "Requirement", "Risk"],
            [[m.point, m.mechanism, m.est_revenue_band_usd, m.requirement, m.risk] for m in f.monetization],
        )
    )
    add("")
    add("**Token-saving strategy**")
    add("")
    add(
        _table(
            ["Technique", "Where", "Savings", "Implementation"],
            [[t.technique, t.applied_where, f"{t.est_savings_pct}%", t.implementation] for t in f.token_strategy],
        )
    )
    add("")
    ledger = f.token_ledger
    add(
        _table(
            ["Token ledger", "Value"],
            [
                ["Measured input tokens", f"{ledger.get('measured_input_tokens', 0):,}"],
                ["Measured output tokens", f"{ledger.get('measured_output_tokens', 0):,}"],
                ["Context not re-sent (chars)", f"{ledger.get('context_chars_saved', 0):,}"],
                ["Actual cost", f"${ledger.get('actual_cost_usd', 0):.4f}"],
                ["Hypothetical hosted-model cost", f"${ledger.get('hypothetical_cost_usd', 0):.4f}"],
                ["Cache policy", ledger.get("cache_policy", "")],
            ],
        )
    )
    add("")
    add("**Priority actions**")
    add("")
    add(_bullets(f.priority_actions))
    add("")

    # -- 5. Legal & security ----------------------------------------------
    add("## 5. Compliance & security audit")
    add("")
    add(f"**KO** {ls.summary_ko}")
    add("")
    add(f"**EN** {ls.summary_en}")
    add("")
    add("**Security controls**")
    add("")
    add(
        _table(
            ["Control", "Status", "Evidence", "Residual risk"],
            [[c.control, c.status, c.evidence, c.residual_risk] for c in ls.security_checks],
        )
    )
    add("")
    add("**PII handling**")
    add("")
    add(_bullets(ls.pii_masking_report))
    add("")
    add("**Legal checklist**")
    add("")
    add(
        _table(
            ["Area", "Item", "Scope", "Status", "Action"],
            [[i.area, i.item, i.scope, i.status, i.action] for i in ls.legal_checklist],
        )
    )
    add("")
    add("**Market compliance**")
    add("")
    for market, notes in ls.market_compliance.items():
        add(f"- **{market}**")
        for note in notes:
            add(f"  - {note}")
    add("")
    add("**Pre-publish gate**")
    add("")
    add("\n".join(ls.pre_publish_gate))
    add("")
    add(f"> **Disclaimer** — {ls.disclaimer}")
    add("")
    add("---")
    add(f"Generated by local-to-global-previs v{meta.app_version} · report `{meta.report_id}` · no video rendering, no paid API.")

    return "\n".join(lines) + "\n"
