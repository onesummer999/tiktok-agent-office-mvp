"""Per-agent digests for the live desk.

Each stage of the pipeline ends with one small, honest summary the dashboard can
put on a lead card: a single line of the agent's own Korean summary, the count
that card stands for (cuts, legal items, …), and a few facts from the *same*
report. Nothing is estimated or invented here — every number is read off the
typed output the agent just produced.
"""

from __future__ import annotations

from typing import Any

#: Which report tab a lead's detail lives in (see the dashboard tabs).
SECTION_BY_AGENT: dict[str, str] = {
    "discovery": "overview",
    "video": "direction",
    "writer": "story",
    "finance": "revenue",
    "legal_security": "legal",
}


def _first_sentence(text: str, limit: int = 96) -> str:
    value = (text or "").strip().replace("\n", " ")
    cut = value.find(". ")
    if cut != -1:
        value = value[: cut + 1]
    if len(value) > limit:
        value = value[: limit - 1].rstrip() + "…"
    return value


def _digest(summary_ko: str, label: str, value: int, unit: str, facts: list[tuple[str, str]], section: str) -> dict[str, Any]:
    return {
        "summary": _first_sentence(summary_ko),
        "summary_full": (summary_ko or "").strip(),
        "metric": {"label": label, "value": int(value), "unit": unit},
        "facts": [{"label": k, "value": v} for k, v in facts],
        "section": section,
    }


def stage_digest(agent_id: str, output: Any) -> dict[str, Any]:
    """Build the card digest for one finished agent stage."""
    section = SECTION_BY_AGENT.get(agent_id, "overview")

    if agent_id == "discovery":
        hooks = len(output.hook_timeline)
        return _digest(
            output.summary_ko,
            "오프닝 훅 비트",
            hooks,
            "비트",
            [
                ("장면", output.scene_category_ko),
                ("핵심 오브젝트", output.ontology.core_object),
                ("호기심 키워드", f"{len(output.global_curiosity_keywords)}개"),
                ("훅 윈도우", f"{output.hook_window_sec:g}초"),
            ],
            section,
        )

    if agent_id == "video":
        cuts = len(output.cuts)
        return _digest(
            output.summary_ko,
            "연출 컷",
            cuts,
            "컷",
            [
                ("러닝타임", f"{output.total_runtime_sec:g}초"),
                ("컷 수", f"{cuts}컷 · {output.aspect_ratio}"),
                ("비트 싱크", f"{output.beat_sync_bpm}BPM"),
                ("최소 장비", f"{len(output.equipment_min)}점"),
            ],
            section,
        )

    if agent_id == "writer":
        panels = len(output.webtoon_panels)
        return _digest(
            output.summary_ko,
            "4컷 웹툰 패널",
            panels,
            "컷",
            [
                ("로그라인", output.logline),
                ("웹툰 패널", f"{panels}컷"),
                ("숏폼 비트", f"{len(output.shortform_script)}개"),
                ("로컬라이즈", ", ".join(sorted(output.localisation_notes)) or "—"),
            ],
            section,
        )

    if agent_id == "finance":
        osmu = len(output.osmu)
        return _digest(
            output.summary_ko,
            "OSMU 재가공 경로",
            osmu,
            "경로",
            [
                ("재가공 경로", f"{osmu}종"),
                ("수익화 지점", f"{len(output.monetization)}곳"),
                ("우선 실행", f"{len(output.priority_actions)}건"),
                ("실행 비용", "$0.00 (rule-based)"),
            ],
            section,
        )

    if agent_id == "legal_security":
        items = len(output.legal_checklist)
        passed = sum(1 for check in output.security_checks if check.status == "pass")
        required = sum(1 for item in output.legal_checklist if item.status == "action-required")
        review = sum(1 for item in output.legal_checklist if item.status == "review")
        return _digest(
            output.summary_ko,
            "법률 체크 항목",
            items,
            "항목",
            [
                ("보안 통제", f"{passed}/{len(output.security_checks)} 통과"),
                ("필수 조치", f"{required}건"),
                ("사람 검토", f"{review}건"),
                ("공개 전 게이트", f"{len(output.pre_publish_gate)}단계"),
            ],
            section,
        )

    return _digest(
        getattr(output, "summary_ko", ""),
        "산출물",
        0,
        "",
        [],
        section,
    )
