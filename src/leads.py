"""The five team leads — one face, one role, one output metric each.

This is the single source of truth behind the lead board: the Jinja template
renders a card per entry, ``/api/agents`` reports the same data, and
``scripts/make_assets.py`` draws the README screenshot from it, so the three
never drift apart.

Cards carry no personal names: ``name`` is a short role handle ("디스커버",
"영상"), ``role`` is the desk title it belongs to ("디스커버 팀장"), and
``agent_id`` is the real pipeline agent the card stands for.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Lead:
    agent_id: str
    name: str          # short role handle shown big on the card, e.g. "디스커버"
    role: str          # Korean desk role, e.g. "디스커버 팀장"
    title: str         # one-line speciality
    image: str         # static path, served from static/img/leads/
    metric_label: str  # what the card's number counts
    metric_unit: str


LEADS: tuple[Lead, ...] = (
    Lead(
        agent_id="discovery",
        name="디스커버",
        role="디스커버 팀장",
        title="온톨로지 분석관",
        image="lead-discovery.jpg",
        metric_label="오프닝 훅 비트",
        metric_unit="비트",
    ),
    Lead(
        agent_id="video",
        name="영상",
        role="영상 팀장",
        title="틱톡 디렉터 · 10년차",
        image="lead-video.jpg",
        metric_label="연출 컷",
        metric_unit="컷",
    ),
    Lead(
        agent_id="writer",
        name="라이터",
        role="라이터 팀장",
        title="글로벌 스토리텔러",
        image="lead-writer-intl.jpg",
        metric_label="4컷 웹툰 패널",
        metric_unit="컷",
    ),
    Lead(
        agent_id="finance",
        name="재무",
        role="재무 부장",
        title="수익·토큰 전략가",
        image="lead-finance.jpg",
        metric_label="OSMU 재가공 경로",
        metric_unit="경로",
    ),
    Lead(
        agent_id="legal_security",
        name="법률·보안",
        role="법률·보안 부장",
        title="컴프라이언스 검증관",
        image="lead-legal.jpg",
        metric_label="법률 체크 항목",
        metric_unit="항목",
    ),
)

LEADS_BY_AGENT: dict[str, Lead] = {lead.agent_id: lead for lead in LEADS}
LEADS_BY_IMAGE_STEM: dict[str, Lead] = {lead.image.rsplit(".", 1)[0]: lead for lead in LEADS}
