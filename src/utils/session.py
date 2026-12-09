"""Per-session temp folders with TTL-based auto-cleanup.

A session is one uploaded photo plus its generated report. Its folder name is a
fresh URL-safe token; nothing the browser sends is ever used as a path segment.
Folders are created with ``0700`` and removed when they expire, on explicit
delete, and on application shutdown.
"""

from __future__ import annotations

import json
import re
import secrets
import shutil
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

TOKEN_RE = re.compile(r"^[A-Za-z0-9_-]{20,64}$")


class SessionError(Exception):
    def __init__(self, code: str, message: str, status_code: int = 404) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.status_code = status_code


@dataclass
class Session:
    token: str
    path: Path
    created_at: float
    expires_at: float

    @property
    def photo_path(self) -> Path:
        return self.path / "photo.jpg"

    @property
    def preview_path(self) -> Path:
        return self.path / "preview.jpg"

    @property
    def report_json_path(self) -> Path:
        return self.path / "report.json"

    @property
    def report_md_path(self) -> Path:
        return self.path / "report.md"

    @property
    def meta_path(self) -> Path:
        return self.path / "session.json"

    def expired(self, now: float | None = None) -> bool:
        return (now if now is not None else time.time()) >= self.expires_at


class SessionStore:
    def __init__(self, root: Path, ttl_minutes: int = 30, ttl_seconds: int | None = None) -> None:
        self.root = Path(root)
        self.ttl_seconds = float(ttl_seconds if ttl_seconds is not None else ttl_minutes * 60)
        self.root.mkdir(parents=True, exist_ok=True)
        try:
            self.root.chmod(0o700)
        except OSError:  # pragma: no cover - non-POSIX filesystems
            pass

    # -- lifecycle ---------------------------------------------------------
    def create(self) -> Session:
        token = secrets.token_urlsafe(24)
        if not TOKEN_RE.match(token):  # pragma: no cover - token_urlsafe always matches
            raise SessionError("session_error", "Could not allocate a session token.", 500)
        path = self.root / token
        path.mkdir(parents=True, exist_ok=False)
        try:
            path.chmod(0o700)
        except OSError:  # pragma: no cover
            pass
        now = time.time()
        session = Session(token=token, path=path, created_at=now, expires_at=now + self.ttl_seconds)
        self._write_meta(session)
        return session

    def get(self, token: str, touch: bool = True) -> Session:
        if not token or not TOKEN_RE.match(token):
            raise SessionError("invalid_session", "Session id is not valid.")
        path = (self.root / token).resolve()
        root = self.root.resolve()
        if root not in path.parents:
            raise SessionError("invalid_session", "Session path escapes the session root.")
        if not path.is_dir():
            raise SessionError("session_not_found", "That session no longer exists or has expired.")
        meta = self._read_meta(path)
        now = time.time()
        created = float(meta.get("created_at", now))
        expires = float(meta.get("expires_at", created + self.ttl_seconds))
        session = Session(token=token, path=path, created_at=created, expires_at=expires)
        if session.expired(now):
            self._remove(path)
            raise SessionError("session_expired", "That session has expired and its files were removed.")
        if touch:
            session.expires_at = now + self.ttl_seconds
            self._write_meta(session)
        return session

    def delete(self, token: str) -> bool:
        try:
            session = self.get(token, touch=False)
        except SessionError:
            return False
        return self._remove(session.path)

    def sweep(self) -> int:
        """Delete expired session folders. Returns the number removed."""
        now = time.time()
        removed = 0
        if not self.root.exists():
            return 0
        for entry in self.root.iterdir():
            if not entry.is_dir():
                continue
            meta = self._read_meta(entry)
            created = float(meta.get("created_at", 0) or 0)
            expires = float(meta.get("expires_at", created + self.ttl_seconds))
            if now >= expires:
                if self._remove(entry):
                    removed += 1
        return removed

    def purge_all(self) -> int:
        """Remove every session folder (used by tests and shutdown)."""
        count = 0
        if not self.root.exists():
            return 0
        for entry in list(self.root.iterdir()):
            if entry.is_dir() and self._remove(entry):
                count += 1
        return count

    def stats(self) -> dict[str, int]:
        folders = [p for p in self.root.iterdir() if p.is_dir()] if self.root.exists() else []
        return {"sessions": len(folders)}

    # -- files -------------------------------------------------------------
    def write_photo(self, session: Session, sanitized: bytes) -> Path:
        session.photo_path.write_bytes(sanitized)
        session.preview_path.write_bytes(sanitized)
        self._secure(session.photo_path)
        self._secure(session.preview_path)
        return session.photo_path

    def write_json(self, session: Session, payload: dict[str, Any], name: str = "report.json") -> Path:
        target = session.path / name
        target.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        self._secure(target)
        return target

    def write_text(self, session: Session, text: str, name: str = "report.md") -> Path:
        target = session.path / name
        target.write_text(text, encoding="utf-8")
        self._secure(target)
        return target

    # -- internal ----------------------------------------------------------
    def _secure(self, path: Path) -> None:
        try:
            path.chmod(0o600)
        except OSError:  # pragma: no cover
            pass

    def _write_meta(self, session: Session) -> None:
        payload = {
            "created_at": session.created_at,
            "expires_at": session.expires_at,
            "ttl_seconds": self.ttl_seconds,
        }
        session.meta_path.write_text(json.dumps(payload), encoding="utf-8")
        self._secure(session.meta_path)

    def _read_meta(self, path: Path) -> dict[str, Any]:
        meta_path = path / "session.json"
        try:
            return json.loads(meta_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {}

    def _remove(self, path: Path) -> bool:
        root = self.root.resolve()
        target = path.resolve()
        if root not in target.parents:
            return False
        shutil.rmtree(target, ignore_errors=True)
        return True
