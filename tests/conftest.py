"""Test fixtures.

Environment is pinned *before* ``src.main`` is imported, because the app reads
its settings once at import time (mirroring production startup).
"""

from __future__ import annotations

import os
import shutil
import tempfile
from pathlib import Path

TEST_DATA_DIR = Path(tempfile.mkdtemp(prefix="previs-tests-"))
os.environ["PREVIS_DATA_DIR"] = str(TEST_DATA_DIR)
os.environ["PREVIS_UPLOAD_MAX_MB"] = "2"
os.environ["PREVIS_IMAGE_MAX_PIXELS"] = "4000000"
os.environ["PREVIS_SESSION_TTL_MINUTES"] = "30"
os.environ["PREVIS_CLEANUP_INTERVAL_SECONDS"] = "30"
os.environ["PREVIS_MASK_PII"] = "true"
os.environ["PREVIS_STRIP_EXIF"] = "true"
# Live-desk display pacing off: tests should see the real pipeline speed.
os.environ["PREVIS_MIN_STAGE_MS"] = "0"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from src.config import get_settings, reset_settings_cache  # noqa: E402
from src.main import app  # noqa: E402

FIXTURES = Path(__file__).resolve().parents[1] / "docs" / "images"
SAMPLE_PHOTO = FIXTURES / "sample-input.jpg"

MEMO = "퇴근하고 편의점에서 컵라면 끓여 먹는 중. 옆자리 공시생이 삼각김밥 먹고 있음."


@pytest.fixture(scope="session")
def client():
    reset_settings_cache()
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture(scope="session")
def photo_bytes() -> bytes:
    if not SAMPLE_PHOTO.exists():
        pytest.fail("docs/images/sample-input.jpg is missing; run scripts/make_sample_photo.py")
    return SAMPLE_PHOTO.read_bytes()


@pytest.fixture()
def analyze(client, photo_bytes):
    def _analyze(memo: str = MEMO, markets: str = "PH,TW,EU", purpose: str = "personal", name: str = "night.jpg"):
        return client.post(
            "/api/analyze",
            files={"photo": (name, photo_bytes, "image/jpeg")},
            data={"memo": memo, "markets": markets, "purpose": purpose},
        )

    return _analyze


def pytest_sessionfinish(session, exitstatus):  # noqa: ARG001
    shutil.rmtree(TEST_DATA_DIR, ignore_errors=True)
