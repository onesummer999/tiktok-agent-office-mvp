"""Unit tests for validation, masking, EXIF stripping and session lifecycle."""

from __future__ import annotations

import io
import time
from dataclasses import replace
from pathlib import Path

import pytest
from PIL import Image

from src.config import get_settings
from src.utils.security import (
    UploadError,
    detect_ip_terms,
    mask_pii,
    safe_log_text,
    validate_upload,
)
from src.utils.session import SessionError, SessionStore


def _jpeg(width: int = 640, height: int = 480, exif: bool = False) -> bytes:
    image = Image.new("RGB", (width, height), (120, 90, 60))
    buffer = io.BytesIO()
    kwargs = {"format": "JPEG", "quality": 85}
    if exif:
        exif_obj = Image.Exif()
        exif_obj[0x010F] = "TestCamera"  # Make
        exif_obj[0x0112] = 1
        kwargs["exif"] = exif_obj
    image.save(buffer, **kwargs)
    return buffer.getvalue()


# --------------------------------------------------------------------------- #
# masking
# --------------------------------------------------------------------------- #
def test_mask_pii_handles_korean_entities():
    memo = (
        "친구 010-1234-5678, 메일 hello@example.co.kr, 주민번호 900101-1234567, "
        "카드 1234-5678-9012-3456, 서울시 강남구 테헤란로 123"
    )
    masked, findings = mask_pii(memo)
    assert "010-1234-5678" not in masked
    assert "hello@example.co.kr" not in masked
    assert "900101-1234567" not in masked
    assert "1234-5678-9012-3456" not in masked
    assert "테헤란로 123" not in masked
    assert {"phone_kr", "email", "resident_id", "card_number", "address_kr"} <= set(findings)


def test_mask_pii_keeps_ordinary_numbers():
    memo = "2호선 타고 3시에 도착, 3,500원짜리 김밥"
    masked, findings = mask_pii(memo)
    assert masked == memo
    assert findings == []


def test_mask_pii_is_idempotent():
    once, _ = mask_pii("연락 010-1111-2222")
    twice, _ = mask_pii(once)
    assert once == twice


def test_safe_log_text_truncates_and_masks():
    text = safe_log_text("010-1111-2222 " + "x" * 300, limit=40)
    assert "010-1111-2222" not in text
    assert len(text) <= 40


# --------------------------------------------------------------------------- #
# IP terms
# --------------------------------------------------------------------------- #
def test_ip_terms_use_word_boundaries():
    assert detect_ip_terms("오늘 BTS 노래 들었음") == ["bts"]
    assert detect_ip_terms("five people arrived in a live show") == []
    assert "blackpink" not in [t for t in detect_ip_terms("블랙핑크 포스터") if t.isascii()]
    assert "블랙핑크" in detect_ip_terms("블랙핑크 포스터")


# --------------------------------------------------------------------------- #
# upload validation
# --------------------------------------------------------------------------- #
def test_accepts_valid_jpeg_and_returns_signals():
    settings = get_settings()
    validated = validate_upload("photo.JPG", "image/jpeg", _jpeg(), settings)
    assert validated.width == 640
    assert validated.height == 480
    assert validated.extension == "jpg"
    assert validated.mime == "image/jpeg"
    assert validated.source_format == "JPEG"


def test_strips_exif_on_reencode():
    settings = get_settings()
    raw = _jpeg(exif=True)
    validated = validate_upload("photo.jpg", "image/jpeg", raw, settings)
    assert validated.exif_present is True
    assert not dict(validated.image.getexif())
    assert b"TestCamera" not in validated.sanitized_bytes


def test_rejects_empty_and_bad_extension():
    settings = get_settings()
    with pytest.raises(UploadError) as empty:
        validate_upload("photo.jpg", "image/jpeg", b"", settings)
    assert empty.value.code == "empty_file"

    with pytest.raises(UploadError) as ext:
        validate_upload("photo.bmp", "image/bmp", _jpeg(), settings)
    assert ext.value.code == "unsupported_extension"


def test_rejects_png_header_named_jpg():
    settings = get_settings()
    buffer = io.BytesIO()
    Image.new("RGB", (64, 64), (0, 0, 0)).save(buffer, format="PNG")
    with pytest.raises(UploadError) as exc:
        validate_upload("photo.jpg", "image/jpeg", buffer.getvalue(), settings)
    assert exc.value.code == "extension_mismatch"


def test_rejects_tiny_image():
    settings = get_settings()
    with pytest.raises(UploadError) as exc:
        validate_upload("tiny.jpg", "image/jpeg", _jpeg(16, 16), settings)
    assert exc.value.code == "image_too_small"


def test_pixel_cap_is_enforced():
    settings = replace(get_settings(), image_max_pixels=100_000)
    with pytest.raises(UploadError) as exc:
        validate_upload("big.jpg", "image/jpeg", _jpeg(800, 600), settings)
    assert exc.value.code == "image_too_large"


def test_size_cap_is_enforced():
    settings = replace(get_settings(), upload_max_mb=1)
    with pytest.raises(UploadError) as exc:
        validate_upload("big.jpg", "image/jpeg", _jpeg() + b"0" * (1024 * 1024), settings)
    assert exc.value.code == "file_too_large"
    assert exc.value.status_code == 413


# --------------------------------------------------------------------------- #
# session store
# --------------------------------------------------------------------------- #
def test_session_folders_are_isolated_and_private(tmp_path: Path):
    store = SessionStore(tmp_path / "sessions", ttl_seconds=60)
    first = store.create()
    second = store.create()
    assert first.token != second.token
    assert first.path != second.path
    store.write_photo(first, _jpeg())
    assert first.photo_path.exists()
    assert not second.photo_path.exists()
    assert oct(first.path.stat().st_mode)[-3:] == "700"


def test_session_expires_and_sweeps(tmp_path: Path):
    store = SessionStore(tmp_path / "sessions", ttl_seconds=0.05)
    session = store.create()
    time.sleep(0.08)
    with pytest.raises(SessionError) as exc:
        store.get(session.token)
    assert exc.value.code in {"session_expired", "session_not_found"}
    assert store.sweep() == 0


def test_session_rejects_path_tokens(tmp_path: Path):
    store = SessionStore(tmp_path / "sessions", ttl_seconds=60)
    for token in ("../../etc/passwd", "a/b", "..", "short", "x" * 200):
        with pytest.raises(SessionError):
            store.get(token)


def test_session_touch_extends_expiry(tmp_path: Path):
    store = SessionStore(tmp_path / "sessions", ttl_seconds=0.4)
    session = store.create()
    time.sleep(0.25)
    store.get(session.token)  # touch
    time.sleep(0.25)
    assert store.get(session.token).token == session.token
