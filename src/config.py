"""Runtime configuration for local-to-global-previs.

Every knob is read from the environment (optionally via a local ``.env``) so the
same code runs unchanged on a laptop, in CI, or behind an n8n HTTP node.
No value here triggers a paid API call: the shipped engine is fully offline.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]

ALLOWED_EXTENSIONS: frozenset[str] = frozenset({".jpg", ".jpeg", ".png", ".webp"})
ALLOWED_MIME_TYPES: frozenset[str] = frozenset(
    {"image/jpeg", "image/jpg", "image/png", "image/webp", "application/octet-stream"}
)
MAX_MEMO_CHARS = 600
MIN_MEMO_CHARS = 2

#: Distribution markets the pipeline localises for.
MARKETS: tuple[str, ...] = ("PH", "TW", "EU")

MARKET_LABELS: dict[str, str] = {
    "PH": "Philippines",
    "TW": "Taiwan",
    "EU": "Europe",
}


def _load_dotenv() -> None:
    try:  # python-dotenv is a hard requirement, but never fail hard on import
        from dotenv import load_dotenv
    except Exception:  # pragma: no cover - defensive
        return
    load_dotenv(PROJECT_ROOT / ".env", override=False)


def _as_bool(raw: str | None, default: bool) -> bool:
    if raw is None or raw.strip() == "":
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


def _as_int(raw: str | None, default: int, minimum: int | None = None, maximum: int | None = None) -> int:
    try:
        value = int(str(raw).strip()) if raw not in (None, "") else default
    except (TypeError, ValueError):
        value = default
    if minimum is not None:
        value = max(minimum, value)
    if maximum is not None:
        value = min(maximum, value)
    return value


@dataclass(frozen=True)
class Settings:
    host: str = "127.0.0.1"
    port: int = 8787
    log_level: str = "info"
    upload_max_mb: int = 8
    image_max_pixels: int = 24_000_000
    session_ttl_minutes: int = 30
    cleanup_interval_seconds: int = 300
    data_dir: Path = field(default_factory=lambda: PROJECT_ROOT / "data")
    mask_pii: bool = True
    strip_exif: bool = True
    engine: str = "rule-based"
    allowed_origins: tuple[str, ...] = ()
    #: Display pacing for the live desk: each stage event is held back to at
    #: least this many ms so a human can read the card. 0 disables pacing.
    #: The measured agent time reported alongside is always the real one.
    min_stage_ms: int = 600

    @property
    def upload_max_bytes(self) -> int:
        return self.upload_max_mb * 1024 * 1024

    @property
    def sessions_dir(self) -> Path:
        return self.data_dir / "sessions"

    @property
    def is_local_only(self) -> bool:
        return self.host in {"127.0.0.1", "localhost", "::1"}

    def ensure_dirs(self) -> None:
        self.sessions_dir.mkdir(parents=True, exist_ok=True)


def _read_settings() -> Settings:
    _load_dotenv()
    raw_dir = os.getenv("PREVIS_DATA_DIR", "data").strip() or "data"
    data_dir = Path(raw_dir)
    if not data_dir.is_absolute():
        data_dir = PROJECT_ROOT / data_dir
    origins = tuple(
        origin.strip().rstrip("/")
        for origin in os.getenv("PREVIS_ALLOWED_ORIGINS", "").split(",")
        if origin.strip()
    )
    return Settings(
        host=os.getenv("PREVIS_HOST", "127.0.0.1").strip() or "127.0.0.1",
        port=_as_int(os.getenv("PREVIS_PORT"), 8787, 1, 65535),
        log_level=(os.getenv("PREVIS_LOG_LEVEL", "info").strip().lower() or "info"),
        upload_max_mb=_as_int(os.getenv("PREVIS_UPLOAD_MAX_MB"), 8, 1, 64),
        image_max_pixels=_as_int(os.getenv("PREVIS_IMAGE_MAX_PIXELS"), 24_000_000, 10_000, 200_000_000),
        session_ttl_minutes=_as_int(os.getenv("PREVIS_SESSION_TTL_MINUTES"), 30, 1, 1440),
        cleanup_interval_seconds=_as_int(os.getenv("PREVIS_CLEANUP_INTERVAL_SECONDS"), 300, 10, 86_400),
        data_dir=data_dir,
        mask_pii=_as_bool(os.getenv("PREVIS_MASK_PII"), True),
        strip_exif=_as_bool(os.getenv("PREVIS_STRIP_EXIF"), True),
        engine=(os.getenv("PREVIS_ENGINE", "rule-based").strip() or "rule-based"),
        allowed_origins=origins,
        min_stage_ms=_as_int(os.getenv("PREVIS_MIN_STAGE_MS"), 600, 0, 5000),
    )


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return _read_settings()


def reset_settings_cache() -> None:
    """Test helper: re-read the environment on the next ``get_settings()``."""
    get_settings.cache_clear()
