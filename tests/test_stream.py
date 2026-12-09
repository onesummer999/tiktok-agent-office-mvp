"""Live desk: the Server-Sent Events pipeline, its ordering, and its safety.

The stream endpoint must report the *real* pipeline, one stage at a time, with
no filesystem path, session token or raw PII leaking into the event payloads.
"""

from __future__ import annotations

import json
import time
from dataclasses import replace
from pathlib import Path

from PIL import Image

from src.config import PROJECT_ROOT

from tests.conftest import MEMO

STREAM = "/api/analyze/stream"
AGENTS = ["discovery", "video", "writer", "finance", "legal_security"]


def parse_events(raw: str) -> list[tuple[str, dict]]:
    events: list[tuple[str, dict]] = []
    for block in raw.split("\n\n"):
        block = block.strip()
        if not block:
            continue
        name = None
        data: list[str] = []
        for line in block.split("\n"):
            if line.startswith("event:"):
                name = line[len("event:"):].strip()
            elif line.startswith("data:"):
                data.append(line[len("data:"):].strip())
        if name and data:
            events.append((name, json.loads("\n".join(data))))
    return events


def open_stream(client, photo_bytes, memo=MEMO, **fields):
    payload = {"memo": memo, "markets": "PH,TW,EU", "purpose": "personal"}
    payload.update(fields)
    with client.stream(
        "POST",
        STREAM,
        files={"photo": ("night.jpg", photo_bytes, "image/jpeg")},
        data=payload,
    ) as response:
        body = "".join(response.iter_text())
        return response, body


def test_stream_emits_five_stages_in_order(client, photo_bytes):
    response, body = open_stream(client, photo_bytes)
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/event-stream")
    assert response.headers["cache-control"] == "no-store"
    assert response.headers["x-content-type-options"] == "nosniff"

    events = parse_events(body)
    assert events[0][0] == "stream_open"
    assert events[0][1]["total"] == 5
    assert events[0][1]["agents"] == AGENTS

    stages = [(name, data["agent_id"]) for name, data in events if name in {"agent_start", "agent_done"}]
    expected = []
    for index, agent_id in enumerate(AGENTS, start=1):
        expected.append(("agent_start", agent_id))
        expected.append(("agent_done", agent_id))
    assert stages == expected

    # indexes run 1..5 on start and stay paired with the agent id
    starts = [data for name, data in events if name == "agent_start"]
    assert [item["index"] for item in starts] == [1, 2, 3, 4, 5]
    assert all(item["persona"] for item in starts)

    assert events[-1][0] == "pipeline_done"
    done = events[-1][1]
    assert done["report_id"].startswith("pvr_")
    assert done["session_id"]
    assert done["cache_hit"] is False
    assert done["json_url"] == f"/api/report/{done['session_id']}"
    assert done["markdown_url"].endswith("/markdown")
    assert [run["agent"] for run in done["runs"]] == AGENTS


def test_stream_reports_measured_time_not_a_guess(client, photo_bytes):
    response, body = open_stream(client, photo_bytes)
    assert response.status_code == 200
    events = parse_events(body)
    dones = [data for name, data in events if name == "agent_done"]
    assert len(dones) == 5
    for item in dones:
        assert isinstance(item["ms"], int) and item["ms"] >= 0
        # tests run with PREVIS_MIN_STAGE_MS=0, so nothing is held back
        assert item["paced_ms"] == 0
        assert item["t_ms"] >= item["ms"] - 1

    finished = events[-1][1]
    measured = sum(item["ms"] for item in dones)
    assert finished["total_ms"] >= measured - 5  # total includes input normalisation
    assert finished["min_stage_ms"] == 0
    assert finished["stream_ms"] >= finished["total_ms"] - 5


def test_stream_digest_matches_the_report(client, photo_bytes):
    response, body = open_stream(client, photo_bytes)
    events = parse_events(body)
    dones = {data["agent_id"]: data for name, data in events if name == "agent_done"}
    done = events[-1][1]

    report = client.get(done["json_url"]).json()["report"]
    assert dones["video"]["digest"]["metric"]["value"] == len(report["video"]["cuts"])
    assert dones["writer"]["digest"]["metric"]["value"] == len(report["writer"]["webtoon_panels"])
    assert dones["finance"]["digest"]["metric"]["value"] == len(report["finance"]["osmu"])
    assert dones["legal_security"]["digest"]["metric"]["value"] == len(report["legal_security"]["legal_checklist"])
    assert dones["discovery"]["digest"]["section"] == "overview"
    assert dones["legal_security"]["digest"]["section"] == "legal"
    assert dones["video"]["digest"]["summary"]


def test_stream_never_leaks_paths_or_the_session_token(client, photo_bytes):
    response, body = open_stream(client, photo_bytes)
    assert response.status_code == 200
    assert str(PROJECT_ROOT) not in body
    assert "data/sessions" not in body
    assert "/workspace" not in body

    events = parse_events(body)
    done = events[-1][1]
    markdown = client.get(done["markdown_url"]).text
    assert done["session_id"] not in markdown
    assert str(PROJECT_ROOT) not in markdown


def test_stream_masks_pii_before_agents(client, photo_bytes):
    memo = "편의점 라면. 연락처 010-9876-5432, 메일 test@example.com"
    response, body = open_stream(client, photo_bytes, memo=memo)
    assert response.status_code == 200
    events = parse_events(body)
    assert events[-1][0] == "pipeline_done"
    assert "010-9876-5432" not in body
    assert "test@example.com" not in body

    done = events[-1][1]
    report = client.get(done["json_url"]).json()["report"]
    assert set(report["meta"]["input"]["masked_entities"]) == {"phone_kr", "email"}
    assert "010-9876-5432" not in report["meta"]["input"]["memo_masked"]


def test_stream_rejects_a_bad_image_with_an_error_event(client):
    with client.stream(
        "POST",
        STREAM,
        files={"photo": ("notes.jpg", b"just some text, not a jpeg", "image/jpeg")},
        data={"memo": MEMO},
    ) as response:
        body = "".join(response.iter_text())
        assert response.status_code == 200
        assert response.headers["content-type"].startswith("text/event-stream")

    events = parse_events(body)
    assert [name for name, _ in events] == ["error"]
    assert events[0][1]["code"] == "invalid_image"
    assert str(PROJECT_ROOT) not in body


def test_stream_without_a_photo_yields_an_error_event(client):
    with client.stream("POST", STREAM, data={"memo": MEMO}) as response:
        body = "".join(response.iter_text())
    events = parse_events(body)
    assert [name for name, _ in events] == ["error"]
    assert events[0][1]["code"] == "missing_photo"


def test_stream_does_not_reuse_the_report_cache(client, photo_bytes):
    _, first_body = open_stream(client, photo_bytes, memo=MEMO + " 캐시 없는 스트림")
    _, second_body = open_stream(client, photo_bytes, memo=MEMO + " 캐시 없는 스트림")
    first = parse_events(first_body)[-1][1]
    second = parse_events(second_body)[-1][1]
    assert first["report_id"] != second["report_id"]
    assert first["cache_hit"] is False and second["cache_hit"] is False


def test_stream_paces_events_when_configured(client, photo_bytes):
    from src.main import app

    original = app.state.settings
    app.state.settings = replace(original, min_stage_ms=120)
    try:
        started = time.perf_counter()
        response, body = open_stream(client, photo_bytes, memo=MEMO + " 페이싱")
        elapsed = time.perf_counter() - started
    finally:
        app.state.settings = original

    assert response.status_code == 200
    events = parse_events(body)
    dones = [data for name, data in events if name == "agent_done"]
    assert len(dones) == 5
    assert all(item["paced_ms"] >= 100 for item in dones)
    finished = events[-1][1]
    assert finished["min_stage_ms"] == 120
    assert finished["stream_ms"] >= 600          # 5 stages × 120 ms display pacing
    assert elapsed >= 0.55
    assert finished["stream_ms"] >= finished["total_ms"]  # pacing only adds screen time


def test_dashboard_shows_the_five_leads(client):
    html = client.get("/").text
    assert html.count('class="lead"') == 5
    for agent_id in AGENTS:
        assert f'data-agent="{agent_id}"' in html
    assert "lead-writer-intl.jpg" in html
    assert "lead-writer.jpg" not in html       # the Korean-writer variant is not shipped
    assert "팀장 보드" in html
    assert "실행 대기열" in html
    assert "text/event-stream" not in html      # no inline script/event wiring

    manifest = client.get("/api/agents").json()["agents"]
    assert [item["id"] for item in manifest] == AGENTS
    assert all(item["lead"]["name"] and item["lead"]["image"].startswith("/static/img/leads/") for item in manifest)


def test_lead_images_are_served_and_optimised(client):
    folder = PROJECT_ROOT / "static" / "img" / "leads"
    images = sorted(folder.glob("lead-*.jpg"))
    assert len(images) == 5
    assert not (folder / "lead-writer.jpg").exists()

    total = 0
    for path in images:
        response = client.get(f"/static/img/leads/{path.name}")
        assert response.status_code == 200
        assert response.headers["content-type"] == "image/jpeg"
        size = len(response.content)
        assert size <= 140 * 1024
        total += size
        with Image.open(path) as image:
            assert image.width == 600
    assert total <= 1024 * 1024
