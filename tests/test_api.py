"""End-to-end API tests: dashboard, upload, validation, reports, sessions."""

from __future__ import annotations

import json
import re

from src.config import PROJECT_ROOT

from tests.conftest import MEMO


def test_health_reports_privacy_posture(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    body = response.json()
    assert body["ok"] is True
    assert body["privacy"]["exif_stripped"] is True
    assert body["privacy"]["pii_masking"] is True
    assert body["limits"]["upload_max_mb"] == 2


def test_agents_manifest_lists_five_in_order(client):
    response = client.get("/api/agents")
    assert response.status_code == 200
    agents = [item["id"] for item in response.json()["agents"]]
    assert agents == ["discovery", "video", "writer", "finance", "legal_security"]


def test_report_schema_is_served(client):
    response = client.get("/api/schema/report")
    assert response.status_code == 200
    schema = response.json()
    assert "discovery" in schema["properties"]
    assert "legal_security" in schema["properties"]


def test_dashboard_has_csp_and_no_inline_script(client):
    response = client.get("/")
    assert response.status_code == 200
    csp = response.headers["content-security-policy"]
    assert "default-src 'self'" in csp
    assert "script-src 'self'" in csp
    html = response.text
    assert 'src="/static/js/dashboard.js"' in html
    # No inline <script>…</script> body, no on* handlers.
    assert not re.search(r"<script(?![^>]*src=)[^>]*>.+?</script>", html, re.S)
    assert not re.search(r"<[^>]+\son\w+=", html)
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["x-frame-options"] == "DENY"


def test_analyze_returns_json_and_markdown(analyze):
    response = analyze()
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["ok"] is True
    report = body["report"]

    assert report["meta"]["markets"] == ["PH", "TW", "EU"]
    assert report["discovery"]["scene_category"] == "convenience_store"
    assert report["discovery"]["ontology"]["core_object"] == "cup ramen"
    assert len(report["video"]["cuts"]) >= 7
    assert len(report["writer"]["webtoon_panels"]) == 4
    assert report["legal_security"]["security_checks"]
    assert body["markdown"].startswith("# Previs Report")

    # durations sum exactly to the declared runtime
    total = round(sum(cut["duration_sec"] for cut in report["video"]["cuts"]), 1)
    assert total == report["video"]["total_runtime_sec"]

    # five agents measured, in order
    assert [run["agent"] for run in report["meta"]["runs"]] == [
        "discovery",
        "video",
        "writer",
        "finance",
        "legal_security",
    ]


def test_analyze_masks_pii_before_agents(analyze):
    response = analyze(memo="편의점 라면. 연락처 010-9876-5432, 메일 test@example.com")
    assert response.status_code == 200
    report = response.json()["report"]
    memo = report["meta"]["input"]["memo_masked"]
    assert "010-9876-5432" not in memo
    assert "test@example.com" not in memo
    assert "[REDACTED-PHONE]" in memo
    assert set(report["meta"]["input"]["masked_entities"]) == {"phone_kr", "email"}


def test_report_files_and_downloads(client, analyze):
    body = analyze().json()
    session_id = body["session_id"]

    preview = client.get(body["preview_url"])
    assert preview.status_code == 200
    assert preview.headers["content-type"] == "image/jpeg"
    assert preview.headers["cache-control"] == "no-store"

    report_json = client.get(body["json_url"])
    assert report_json.status_code == 200
    assert report_json.json()["report"]["meta"]["report_id"] == body["report_id"]

    markdown = client.get(body["markdown_url"])
    assert markdown.status_code == 200
    assert "attachment" in markdown.headers["content-disposition"]
    assert markdown.text.startswith("# Previs Report")

    download_json = client.get(body["json_url"] + "?download=1")
    assert "attachment" in download_json.headers["content-disposition"]

    # report body never leaks a filesystem path or the session token
    assert str(PROJECT_ROOT) not in markdown.text
    assert session_id not in markdown.text
    assert str(PROJECT_ROOT) not in json.dumps(body)


def test_rejects_unsupported_extension(client, photo_bytes):
    response = client.post(
        "/api/analyze",
        files={"photo": ("anim.gif", photo_bytes, "image/jpeg")},
        data={"memo": MEMO},
    )
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "unsupported_extension"


def test_rejects_extension_mismatch(client, photo_bytes):
    response = client.post(
        "/api/analyze",
        files={"photo": ("actually-jpeg.png", photo_bytes, "image/png")},
        data={"memo": MEMO},
    )
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "extension_mismatch"


def test_rejects_not_an_image(client):
    response = client.post(
        "/api/analyze",
        files={"photo": ("notes.jpg", b"just some text, definitely not a jpeg", "image/jpeg")},
        data={"memo": MEMO},
    )
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "invalid_image"


def test_rejects_oversized_upload(client):
    oversized = b"\xff\xd8\xff" + b"0" * (3 * 1024 * 1024)
    response = client.post(
        "/api/analyze",
        files={"photo": ("huge.jpg", oversized, "image/jpeg")},
        data={"memo": MEMO},
    )
    assert response.status_code == 413
    assert response.json()["error"]["code"] in {"file_too_large", "payload_too_large"}


def test_rejects_bad_memo(client, photo_bytes):
    short = client.post("/api/analyze", files={"photo": ("a.jpg", photo_bytes, "image/jpeg")}, data={"memo": " "})
    assert short.status_code == 400
    assert short.json()["error"]["code"] == "memo_too_short"

    long = client.post(
        "/api/analyze",
        files={"photo": ("a.jpg", photo_bytes, "image/jpeg")},
        data={"memo": "가" * 601},
    )
    assert long.status_code == 413
    assert long.json()["error"]["code"] == "memo_too_long"


def test_markets_subset_and_purpose(client, analyze):
    body = analyze(markets="TW,PH", purpose="brand").json()["report"]
    assert [m for m in body["meta"]["markets"]] == ["PH", "TW"]
    keywords = {k["market"] for k in body["discovery"]["global_curiosity_keywords"]}
    assert keywords == {"PH", "TW"}
    assert body["meta"]["purpose"] == "brand"


def test_session_isolation_and_delete(client, analyze):
    first = analyze(memo=MEMO + " 첫 번째").json()
    second = analyze(memo=MEMO + " 두 번째").json()

    assert first["session_id"] != second["session_id"]
    assert client.get(first["json_url"]).status_code == 200
    assert client.get(second["json_url"]).status_code == 200

    deleted = client.delete(f"/api/session/{first['session_id']}")
    assert deleted.status_code == 200
    assert client.get(first["json_url"]).status_code == 404
    # the other session is untouched
    assert client.get(second["json_url"]).status_code == 200


def test_unknown_and_invalid_sessions(client):
    missing = client.get("/api/report/" + "a" * 32)
    assert missing.status_code == 404
    assert missing.json()["error"]["code"] == "session_not_found"

    invalid = client.get("/api/report/..%2F..%2Fetc")
    assert invalid.status_code in {404, 405}
    assert client.delete("/api/session/short").status_code == 404


def test_base64_endpoint(client, photo_bytes):
    import base64

    response = client.post(
        "/api/analyze/base64",
        json={
            "image_base64": base64.b64encode(photo_bytes).decode(),
            "filename": "night.jpg",
            "memo": MEMO,
            "markets": ["EU"],
            "purpose": "creator",
        },
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["report"]["meta"]["markets"] == ["EU"]


def test_cache_hit_on_repeat_input(client, photo_bytes):
    payload = {"photo": ("night.jpg", photo_bytes, "image/jpeg")}
    data = {"memo": MEMO + " 캐시 테스트", "markets": "PH,TW,EU", "purpose": "personal"}
    first = client.post("/api/analyze", files=payload, data=data).json()
    second = client.post("/api/analyze", files=payload, data=data).json()
    assert first["report_id"] != second["report_id"]
    assert second["report"]["meta"]["cache_hit"] is True
    assert second["report"]["discovery"]["ontology"] == first["report"]["discovery"]["ontology"]
