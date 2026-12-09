"""Live smoke test: boots uvicorn on a free port, exercises the API, shuts it down.

    python scripts/smoke_test.py [--port 8787]

Uses a temporary data directory, so it never touches your real sessions.
Exit code 0 means every check passed.
"""

from __future__ import annotations

import argparse
import json
import os
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[1]
PHOTO = ROOT / "docs" / "images" / "sample-input.jpg"
MEMO = "퇴근하고 편의점에서 컵라면 끓여 먹는 중. 옆자리 공시생이 삼각김밥 먹고 있음."
AGENTS = ["discovery", "video", "writer", "finance", "legal_security"]

results: list[tuple[bool, str]] = []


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


def check(ok: bool, label: str, detail: str = "") -> None:
    results.append((ok, label))
    mark = "PASS" if ok else "FAIL"
    print(f"[{mark}] {label}" + (f" — {detail}" if detail else ""))


def free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def wait_for(url: str, timeout: float = 30.0) -> bool:
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            if httpx.get(url, timeout=1.0).status_code == 200:
                return True
        except httpx.HTTPError:
            pass
        time.sleep(0.2)
    return False


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=0, help="0 picks a free port")
    args = parser.parse_args()
    port = args.port or free_port()
    base = f"http://127.0.0.1:{port}"

    data_dir = tempfile.mkdtemp(prefix="previs-smoke-")
    env = {
        **os.environ,
        "PREVIS_DATA_DIR": data_dir,
        "PREVIS_PORT": str(port),
        "PREVIS_CLEANUP_INTERVAL_SECONDS": "30",
        # Exercised on purpose: the stream must pace its events, not its work.
        "PREVIS_MIN_STAGE_MS": "120",
    }
    log = open(Path(data_dir) / "server.log", "w", encoding="utf-8")
    server = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "src.main:app", "--host", "127.0.0.1", "--port", str(port)],
        cwd=ROOT,
        env=env,
        stdout=log,
        stderr=subprocess.STDOUT,
    )

    try:
        if not wait_for(f"{base}/api/health"):
            print("server did not start; see", Path(data_dir) / "server.log")
            return 1

        with httpx.Client(base_url=base, timeout=30.0) as client:
            # 1. dashboard + headers
            page = client.get("/")
            check(page.status_code == 200, "GET / returns the dashboard", f"{len(page.text):,} bytes")
            check("script-src 'self'" in page.headers.get("content-security-policy", ""), "CSP header present")
            check("<script" not in page.text.replace('<script src="/static/js/dashboard.js" defer></script>', ""), "no inline <script> in HTML")
            check(page.text.count('class="lead"') == 5, "lead board renders five cards")
            check("팀장 보드" in page.text and "실행 대기열" in page.text, "board + queue zones present")
            check("lead-writer-intl.jpg" in page.text, "writer card uses the international lead portrait")
            check("lead-writer.jpg" not in page.text, "unused Korean writer portrait is not referenced")
            lead_img = client.get("/static/img/leads/lead-discovery.jpg")
            check(
                lead_img.status_code == 200 and lead_img.headers["content-type"] == "image/jpeg" and len(lead_img.content) < 140 * 1024,
                "lead portrait served",
                f"{len(lead_img.content) / 1024:.0f} KB",
            )
            css = client.get("/static/css/dashboard.css")
            check(css.status_code == 200 and len(css.text) > 3000, "static CSS served", f"{len(css.text):,} bytes")
            js = client.get("/static/js/dashboard.js")
            check(js.status_code == 200 and "textContent" in js.text, "static JS served", f"{len(js.text):,} bytes")
            check(".innerHTML" not in js.text and "innerHTML =" not in js.text, "dashboard JS avoids innerHTML")

            # 2. metadata
            health = client.get("/api/health").json()
            check(health["ok"] and health["privacy"]["exif_stripped"], "health reports privacy posture")
            agents = client.get("/api/agents").json()["agents"]
            check([a["id"] for a in agents] == ["discovery", "video", "writer", "finance", "legal_security"], "agent manifest in order")
            check(client.get("/api/schema/report").status_code == 200, "report JSON Schema served")

            # 3. analysis
            with PHOTO.open("rb") as fh:
                body = client.post(
                    "/api/analyze",
                    files={"photo": ("night.jpg", fh.read(), "image/jpeg")},
                    data={"memo": MEMO, "markets": "PH,TW,EU", "purpose": "personal"},
                ).json()
            check(body.get("ok") is True, "POST /api/analyze returns ok")
            report = body["report"]
            check(report["discovery"]["scene_category"] == "convenience_store", "scene classified", report["discovery"]["scene_category"])
            cuts = report["video"]["cuts"]
            runtime = report["video"]["total_runtime_sec"]
            check(abs(sum(c["duration_sec"] for c in cuts) - runtime) < 0.05, "cut durations sum to runtime", f"{runtime:g}s / {len(cuts)} cuts")
            check(len(report["writer"]["webtoon_panels"]) == 4, "four webtoon panels")
            check(len(report["legal_security"]["security_checks"]) >= 10, "security checks present")
            check(body["markdown"].startswith("# Previs Report"), "markdown report generated", f"{len(body['markdown']):,} chars")
            session = body["session_id"]

            # 3b. live desk stream (Server-Sent Events, stage by stage)
            with PHOTO.open("rb") as fh:
                with client.stream(
                    "POST",
                    "/api/analyze/stream",
                    files={"photo": ("night.jpg", fh.read(), "image/jpeg")},
                    data={"memo": MEMO + " 라이브", "markets": "PH,TW", "purpose": "personal"},
                ) as live:
                    check(live.headers.get("content-type", "").startswith("text/event-stream"), "POST /api/analyze/stream returns SSE")
                    check(live.headers.get("x-content-type-options") == "nosniff", "stream keeps security headers")
                    raw = "".join(live.iter_text())

            live_events = parse_events(raw)
            names = [name for name, _ in live_events]
            stage_names = [name for name in names if name in {"agent_start", "agent_done"}]
            expected_stages = [item for agent_id in AGENTS for item in ("agent_start", "agent_done")]
            check(live_events and live_events[0][0] == "stream_open", "stream opens with a manifest")
            check(stage_names == expected_stages, "five agents start and finish in order", f"{len(stage_names)} stage events")
            check(names[-1] == "pipeline_done", "stream ends with pipeline_done")
            done = live_events[-1][1]
            check([run["agent"] for run in done["runs"]] == AGENTS, "pipeline_done lists the five runs")
            check(done["min_stage_ms"] == 120 and done["stream_ms"] >= 600, "events are display-paced", f"real {done['total_ms']}ms / stream {done['stream_ms']}ms")
            check(all(isinstance(item["ms"], int) for name, item in live_events if name == "agent_done"), "each stage reports its measured ms")
            check(str(ROOT) not in raw and "data/sessions" not in raw, "stream leaks no path")
            live_done = done

            # 4. downloads and preview
            preview = client.get(body["preview_url"])
            check(preview.status_code == 200 and preview.headers["content-type"] == "image/jpeg", "preview JPEG served")
            downloaded = client.get(body["markdown_url"])
            check(downloaded.status_code == 200 and "attachment" in downloaded.headers["content-disposition"], "markdown download header")
            check(str(ROOT) not in downloaded.text and session not in downloaded.text, "report leaks no path or session token")

            # 4b. the streamed run is a real, downloadable report
            live_report = client.get(live_done["json_url"])
            check(
                live_report.status_code == 200 and live_report.json()["report"]["meta"]["cache_hit"] is False,
                "streamed report is stored",
            )
            live_md = client.get(live_done["markdown_url"])
            check(live_md.status_code == 200 and live_md.text.startswith("# Previs Report"), "streamed markdown download")
            check(client.delete(f"/api/session/{live_done['session_id']}").status_code == 200, "streamed session delete works")

            # 5. validation failures
            gif = client.post(
                "/api/analyze",
                files={"photo": ("anim.gif", b"GIF89a" + b"0" * 64, "image/gif")},
                data={"memo": MEMO},
            )
            check(gif.status_code == 400 and gif.json()["error"]["code"] == "unsupported_extension", "rejects .gif")
            huge = client.post(
                "/api/analyze",
                files={"photo": ("huge.jpg", b"\xff\xd8\xff" + b"0" * (9 * 1024 * 1024), "image/jpeg")},
                data={"memo": MEMO},
            )
            check(huge.status_code == 413, "rejects 9 MB upload", huge.json()["error"]["code"])
            short = client.post(
                "/api/analyze",
                files={"photo": ("night.jpg", PHOTO.read_bytes(), "image/jpeg")},
                data={"memo": " "},
            )
            check(short.status_code == 400 and short.json()["error"]["code"] == "memo_too_short", "rejects empty memo")

            # 6. session isolation and delete
            with PHOTO.open("rb") as fh:
                second = client.post(
                    "/api/analyze",
                    files={"photo": ("night.jpg", fh.read(), "image/jpeg")},
                    data={"memo": MEMO + " 두 번째", "markets": "TW"},
                ).json()
            check(second["session_id"] != session, "sessions are isolated")
            check(client.delete(f"/api/session/{session}").status_code == 200, "session delete works")
            check(client.get(f"/api/report/{session}").status_code == 404, "deleted session is gone")
            check(client.get(second["json_url"]).status_code == 200, "other session survives")
            check(client.get("/api/report/" + "a" * 32).status_code == 404, "unknown session returns 404")
    finally:
        server.terminate()
        try:
            server.wait(timeout=10)
        except subprocess.TimeoutExpired:
            server.kill()
        log.close()

    passed = sum(1 for ok, _ in results if ok)
    total = len(results)
    print(f"\n{passed}/{total} checks passed")
    if passed != total:
        for ok, label in results:
            if not ok:
                print("  failed:", label)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
