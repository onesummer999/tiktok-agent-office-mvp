"""Upload validation, PII masking and small security helpers.

Security posture (mirrored by the Legal-Security agent's evidence block):

* extension **and** magic-byte allowlist (jpg/png/webp), MIME allowlist
* size cap before decoding, pixel cap against decompression bombs
* every upload is re-encoded, which strips EXIF/GPS and any embedded payload
* stored file names are generated, never taken from the client
* all report text passes through masking before it is written or returned
"""

from __future__ import annotations

import hashlib
import io
import re
from dataclasses import dataclass, field
from pathlib import Path

from PIL import Image, UnidentifiedImageError

from src.config import ALLOWED_EXTENSIONS, ALLOWED_MIME_TYPES, Settings

# Pillow refuses images above this global limit with DecompressionBombError.
Image.MAX_IMAGE_PIXELS = 40_000_000

MAGIC_SIGNATURES: tuple[tuple[str, bytes, str], ...] = (
    ("jpeg", b"\xff\xd8\xff", "JPEG"),
    ("png", b"\x89PNG\r\n\x1a\n", "PNG"),
    ("webp", b"RIFF", "WEBP"),
)

MAX_SIDE = 1600  # re-encode cap; plenty for previs reference
JPEG_QUALITY = 88


class UploadError(Exception):
    """A user-correctable upload problem. Maps to HTTP 400 with a stable code."""

    def __init__(self, code: str, message: str, status_code: int = 400) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.status_code = status_code


@dataclass
class ValidatedPhoto:
    image: Image.Image
    sanitized_bytes: bytes
    extension: str
    mime: str
    source_format: str
    width: int
    height: int
    bytes_in: int
    exif_present: bool
    gps_present: bool
    notes: list[str] = field(default_factory=list)

    @property
    def sha256_12(self) -> str:
        return hashlib.sha256(self.sanitized_bytes).hexdigest()[:12]


def _sniff(data: bytes) -> str | None:
    for name, magic, _label in MAGIC_SIGNATURES:
        if data.startswith(magic):
            if name == "webp" and data[8:12] != b"WEBP":
                continue
            return name
    return None


def _has_gps(exif: Image.Exif) -> bool:
    try:
        return 34853 in exif  # GPSInfo IFD pointer
    except Exception:  # pragma: no cover - malformed EXIF is treated as absent
        return False


def _sanitize(image: Image.Image, strip_exif: bool) -> tuple[bytes, str]:
    """Re-encode to a clean JPEG, downscaling to ``MAX_SIDE`` and dropping EXIF."""
    working = image.copy()
    if working.mode in {"RGBA", "LA", "P"}:
        background = Image.new("RGB", working.size, (255, 255, 255))
        rgba = working.convert("RGBA")
        background.paste(rgba, mask=rgba.split()[-1])
        working = background
    elif working.mode != "RGB":
        working = working.convert("RGB")

    if max(working.size) > MAX_SIDE:
        working.thumbnail((MAX_SIDE, MAX_SIDE), Image.Resampling.LANCZOS)

    buffer = io.BytesIO()
    save_kwargs: dict = {"format": "JPEG", "quality": JPEG_QUALITY, "optimize": True}
    if not strip_exif:
        save_kwargs["exif"] = b""  # still never forward the original EXIF payload
    working.save(buffer, **save_kwargs)
    return buffer.getvalue(), "jpg"


def validate_upload(
    filename: str | None,
    content_type: str | None,
    data: bytes,
    settings: Settings,
) -> ValidatedPhoto:
    """Validate one uploaded photo or raise :class:`UploadError`."""
    display_name = (filename or "").strip()
    extension = Path(display_name).suffix.lower()

    if not data:
        raise UploadError("empty_file", "The uploaded file is empty.")
    if len(data) > settings.upload_max_bytes:
        raise UploadError(
            "file_too_large",
            f"Photo exceeds the {settings.upload_max_mb} MB limit "
            f"({len(data) / 1024 / 1024:.1f} MB received).",
            status_code=413,
        )
    if extension not in ALLOWED_EXTENSIONS:
        raise UploadError(
            "unsupported_extension",
            "Only .jpg, .jpeg, .png and .webp photos are accepted.",
        )
    if content_type and content_type.split(";")[0].strip().lower() not in ALLOWED_MIME_TYPES:
        raise UploadError("unsupported_mime", f"Content type '{content_type}' is not an accepted image type.")

    sniffed = _sniff(data)
    if sniffed is None:
        raise UploadError("invalid_image", "The file header does not match a supported image format.")
    if sniffed == "jpeg" and extension not in {".jpg", ".jpeg"}:
        raise UploadError("extension_mismatch", "File extension does not match the actual image format.")
    if sniffed == "png" and extension != ".png":
        raise UploadError("extension_mismatch", "File extension does not match the actual image format.")
    if sniffed == "webp" and extension != ".webp":
        raise UploadError("extension_mismatch", "File extension does not match the actual image format.")

    try:
        probe = Image.open(io.BytesIO(data))
        probe.verify()
    except (UnidentifiedImageError, OSError, ValueError) as exc:
        raise UploadError("invalid_image", f"The image could not be decoded ({type(exc).__name__}).") from exc

    try:
        image = Image.open(io.BytesIO(data))
        image.load()
    except (Image.DecompressionBombError, UnidentifiedImageError, OSError, ValueError) as exc:
        raise UploadError("invalid_image", "The image is corrupt or too large to decode safely.") from exc

    width, height = image.size
    if width < 32 or height < 32:
        raise UploadError("image_too_small", "Photo must be at least 32×32 pixels.")
    if width * height > settings.image_max_pixels:
        raise UploadError(
            "image_too_large",
            f"Photo has {width * height:,} pixels; the limit is {settings.image_max_pixels:,}.",
            status_code=413,
        )

    try:
        exif = image.getexif()
        exif_present = bool(exif)
        gps_present = _has_gps(exif)
    except Exception:  # pragma: no cover - defensive
        exif_present, gps_present = False, False

    sanitized, ext = _sanitize(image, settings.strip_exif)
    # Re-open the sanitised bytes so downstream analysis only ever sees clean data.
    clean_image = Image.open(io.BytesIO(sanitized))
    clean_image.load()

    notes: list[str] = []
    if gps_present:
        notes.append("GPS EXIF location removed by re-encoding.")
    elif exif_present:
        notes.append("EXIF metadata removed by re-encoding.")

    return ValidatedPhoto(
        image=clean_image,
        sanitized_bytes=sanitized,
        extension=ext,
        mime="image/jpeg",
        source_format=sniffed.upper(),
        width=width,
        height=height,
        bytes_in=len(data),
        exif_present=exif_present,
        gps_present=gps_present,
        notes=notes,
    )


# --------------------------------------------------------------------------- #
# PII masking
# --------------------------------------------------------------------------- #
# Order matters: more specific patterns run first.
PII_PATTERNS: tuple[tuple[str, re.Pattern[str], str], ...] = (
    ("resident_id", re.compile(r"\b\d{6}\s?-\s?[1-4]\d{6}\b"), "[REDACTED-ID]"),
    ("card_number", re.compile(r"\b(?:\d{4}[\s-]){3}\d{4}\b"), "[REDACTED-CARD]"),
    ("phone_kr", re.compile(r"\b0\d{1,2}[\s.-]?\d{3,4}[\s.-]?\d{4}\b"), "[REDACTED-PHONE]"),
    ("phone_intl", re.compile(r"\+\d{1,3}[\s.-]?(?:\d[\s.-]?){7,13}\d"), "[REDACTED-PHONE]"),
    ("email", re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.-]{2,}\b"), "[REDACTED-EMAIL]"),
    ("address_kr", re.compile(r"[가-힣]{2,}(?:특별시|광역시|시|도)\s?[가-힣]{2,}(?:구|군|시)\s?[^\n,;]{0,30}?(?:로|길)\s?\d{1,4}(?:[-\s]?\d{1,4})?"), "[REDACTED-ADDRESS]"),
    ("unit_number", re.compile(r"(?<![\w])\d{1,4}\s?(?:동|호)(?!선|선거|텔)\s?\d{0,4}\s?(?:호)?"), "[REDACTED-ADDRESS]"),
    ("account_number", re.compile(r"\b\d{2,3}-\d{2,6}-\d{4,8}\b"), "[REDACTED-ACCOUNT]"),
    ("url_token", re.compile(r"(?:https?://\S*(?:token|session|key)=\S+)", re.IGNORECASE), "[REDACTED-URL]"),
)


def mask_pii(text: str) -> tuple[str, list[str]]:
    """Return ``(masked_text, findings)`` where findings are sorted unique types."""
    masked = text
    found: list[str] = []
    for name, pattern, replacement in PII_PATTERNS:
        masked, count = pattern.subn(replacement, masked)
        if count:
            found.append(name)
    return masked, sorted(set(found))


def detect_ip_terms(text: str) -> list[str]:
    """Return idol/celebrity/franchise terms present in the memo (flag only)."""
    lowered = text.lower()
    hits: list[str] = []
    for term in _ip_terms():
        if term.isascii():
            if re.search(rf"\b{re.escape(term)}\b", lowered):
                hits.append(term)
        elif term in text:
            hits.append(term)
    return sorted(set(hits))


def _ip_terms() -> tuple[str, ...]:
    from src.knowledge.lexicon import IP_EXCLUSIONS

    return IP_EXCLUSIONS


def safe_log_text(text: str, limit: int = 120) -> str:
    """Mask and truncate user text before it can reach a log line."""
    masked, _ = mask_pii(text)
    masked = re.sub(r"[\r\n\t]+", " ", masked).strip()
    return masked if len(masked) <= limit else masked[: limit - 1] + "…"


def sha256_12(*parts: str) -> str:
    digest = hashlib.sha256()
    for part in parts:
        digest.update(part.encode("utf-8", "ignore"))
        digest.update(b"\x00")
    return digest.hexdigest()[:12]


def content_disposition(filename: str) -> str:
    """Build a safe attachment header value from a generated filename."""
    safe = re.sub(r"[^A-Za-z0-9._-]", "_", filename)[:120] or "report.md"
    return f'attachment; filename="{safe}"'
