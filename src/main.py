"""FastAPI application: dashboard, upload endpoints, report downloads.

Surface map
-----------
GET    /                          web dashboard
POST   /api/analyze               multipart photo + memo → full report (JSON + MD)
POST   /api/analyze/stream        same input, Server-Sent Events stage-by-stage
POST   /api/analyze/base64        JSON variant for n8n / MCP / extensions
GET    /api/report/{sid}          report JSON
GET    /api/report/{sid}/markdown report Markdown (inline or download)
GET    /api/preview/{sid}         sanitised preview JPEG
DELETE /api/session/{sid}         delete a session and its files now
GET    /api/agents                agent manifest (id, persona, stage)
GET    /api/schema/report         JSON Schema of the report
GET    /api/health                liveness + config summary
"""

from __future__ import annotations

import asyncio
import base64
import binascii
import json
import logging
import time
from contextlib import asynccontextmanager, suppress
from dataclasses import dataclass
from typing import Any, AsyncIterator, Iterator

from fastapi import FastAPI, File, Form, Request, UploadFile
from fastapi.exceptions import RequestValidationError
from fastapi.responses import (
    FileResponse,
    HTMLResponse,
    JSONResponse,
    PlainTextResponse,
    StreamingResponse,
)
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from starlette.middleware.base import BaseHTTPMiddleware

from src import __version__
from src.config import (
    ALLOWED_EXTENSIONS,
    MARKET_LABELS,
    MAX_MEMO_CHARS,
    MIN_MEMO_CHARS,
    PROJECT_ROOT,
    Settings,
    get_settings,
)
from src.leads import LEADS
from src.pipeline import Pipeline, PipelineResult
from src.schemas import AnalysisReport, Market, PhotoSignals, Purpose
from src.utils.imaging import analyze_photo
from src.utils.security import (
    UploadError,
    ValidatedPhoto,
    content_disposition,
    mask_pii,
    validate_upload,
)
from src.utils.session import TOKEN_RE, Session, SessionError, SessionStore

logger = logging.getLogger("previs")

STATIC_DIR = PROJECT_ROOT / "static"
TEMPLATE_DIR = PROJECT_ROOT / "templates"

CSP = (
    "default-src 'self'; "
    "img-src 'self' data: blob:; "
    "script-src 'self'; "
    "style-src 'self'; "
    "connect-src 'self'; "
    "font-src 'self'; "
    "object-src 'none'; "
    "base-uri 'none'; "
    "form-action 'self'; "
    "frame-ancestors 'none'"
)

SECURITY_HEADERS = {
    "Content-Security-Policy": CSP,
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "no-referrer",
    "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
    "Cross-Origin-Opener-Policy": "same-origin",
}

MAX_BODY_OVERHEAD = 1_500_000  # multipart envelope allowance on top of the photo cap

SSE_MEDIA_TYPE = "text/event-stream"
SSE_HEADERS = {
    "Cache-Control": "no-store",
    "X-Accel-Buffering": "no",
    "Connection": "keep-alive",
}


def _sse(event: str, payload: dict[str, Any]) -> str:
    """Format one Server-Sent Event (json data on a single line)."""
    return f"event: {event}\ndata: {json.dumps(payload, ensure_ascii=False, separators=(',', ':'))}\n\n"


def _error(code: str, message: str, status: int) -> JSONResponse:
    return JSONResponse(
        status_code=status,
        content={"ok": False, "error": {"code": code, "message": message}},
        headers={"Cache-Control": "no-store"},
    )


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)
        for header, value in SECURITY_HEADERS.items():
            response.headers.setdefault(header, value)
        if request.url.path.startswith("/api/"):
            response.headers.setdefault("Cache-Control", "no-store")
        return response


class BodySizeLimitMiddleware(BaseHTTPMiddleware):
    """Reject an oversized body from its Content-Length before reading it."""

    def __init__(self, app, max_bytes: int) -> None:
        super().__init__(app)
        self.max_bytes = max_bytes

    async def dispatch(self, request: Request, call_next):
        if request.method == "POST" and request.url.path.startswith("/api/analyze"):
            raw_length = request.headers.get("content-length")
            if raw_length and raw_length.isdigit() and int(raw_length) > self.max_bytes:
                return _error(
                    "payload_too_large",
                    f"Request body exceeds the {self.max_bytes // (1024 * 1024)} MB limit.",
                    413,
                )
        return await call_next(request)


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings: Settings = get_settings()
    settings.ensure_dirs()
    app.state.settings = settings
    app.state.store = SessionStore(settings.sessions_dir, ttl_minutes=settings.session_ttl_minutes)
    app.state.pipeline = Pipeline(settings)
    app.state.started_at = time.time()
    app.state.swept = app.state.store.sweep()  # purge leftovers from a previous run

    stop = asyncio.Event()

    async def sweeper() -> None:
        while not stop.is_set():
            try:
                await asyncio.wait_for(stop.wait(), timeout=settings.cleanup_interval_seconds)
            except asyncio.TimeoutError:
                removed = app.state.store.sweep()
                if removed:
                    logger.info("swept %s expired session folders", removed)

    task = asyncio.create_task(sweeper(), name="previs-session-sweeper")
    try:
        yield
    finally:
        stop.set()
        task.cancel()
        with suppress(asyncio.CancelledError):
            await task
        purged = app.state.store.purge_all()
        if purged:
            logger.info("purged %s session folders on shutdown", purged)


def create_app() -> FastAPI:
    app = FastAPI(
        title="Local → Global Previs API",
        version=__version__,
        description=(
            "Photo + memo → 0.3s ontology analysis → directing sheet → 4-cut webtoon & short-form "
            "script → monetisation → security & legal report. Text only, no rendering, no paid API."
        ),
        lifespan=lifespan,
    )

    settings = get_settings()
    app.add_middleware(SecurityHeadersMiddleware)
    app.add_middleware(
        BodySizeLimitMiddleware,
        max_bytes=settings.upload_max_bytes + MAX_BODY_OVERHEAD,
    )
    if settings.allowed_origins:
        from starlette.middleware.cors import CORSMiddleware

        app.add_middleware(
            CORSMiddleware,
            allow_origins=list(settings.allowed_origins),
            allow_methods=["GET", "POST", "DELETE", "OPTIONS"],
            allow_headers=["Content-Type"],
        )

    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")
    templates = Jinja2Templates(directory=str(TEMPLATE_DIR))

    # -- error handlers ---------------------------------------------------
    @app.exception_handler(UploadError)
    async def _upload_error(_request: Request, exc: UploadError) -> JSONResponse:
        return _error(exc.code, exc.message, exc.status_code)

    @app.exception_handler(SessionError)
    async def _session_error(_request: Request, exc: SessionError) -> JSONResponse:
        return _error(exc.code, exc.message, exc.status_code)

    @app.exception_handler(RequestValidationError)
    async def _validation_error(_request: Request, exc: RequestValidationError) -> JSONResponse:
        return _error("invalid_request", "The request fields are missing or malformed.", 422)

    # -- dashboard --------------------------------------------------------
    @app.get("/", response_class=HTMLResponse)
    async def dashboard(request: Request):
        cfg: Settings = request.app.state.settings
        return templates.TemplateResponse(
            request=request,
            name="index.html",
            context={
                "version": __version__,
                "max_mb": cfg.upload_max_mb,
                "max_memo": MAX_MEMO_CHARS,
                "ttl_minutes": cfg.session_ttl_minutes,
                "engine": cfg.engine,
                "min_stage_ms": cfg.min_stage_ms,
                "leads": [
                    {
                        "agent_id": lead.agent_id,
                        "name": lead.name,
                        "role": lead.role,
                        "title": lead.title,
                        "image": lead.image,
                        "metric_label": lead.metric_label,
                        "metric_unit": lead.metric_unit,
                        "index": index,
                    }
                    for index, lead in enumerate(LEADS, start=1)
                ],
                "markets": [{"code": code, "label": MARKET_LABELS[code]} for code in ("PH", "TW", "EU")],
            },
        )

    # -- analysis ---------------------------------------------------------
    @app.post("/api/analyze")
    async def analyze(
        request: Request,
        photo: UploadFile = File(..., description="jpg / jpeg / png / webp"),
        memo: str = Form(..., description="Situation memo, 2–600 characters"),
        markets: str = Form("PH,TW,EU", description="Comma-separated subset of PH,TW,EU"),
        purpose: str = Form("personal", description="personal | tourism | brand | creator"),
    ):
        cfg: Settings = request.app.state.settings
        data = await photo.read(cfg.upload_max_bytes + 1)
        if len(data) > cfg.upload_max_bytes:
            raise UploadError(
                "file_too_large",
                f"Photo exceeds the {cfg.upload_max_mb} MB limit.",
                status_code=413,
            )
        return await _run_analysis(
            settings=cfg,
            store=request.app.state.store,
            pipeline=request.app.state.pipeline,
            data=data,
            filename=photo.filename,
            content_type=photo.content_type,
            memo=memo,
            markets_raw=markets,
            purpose_raw=purpose,
        )

    @app.post("/api/analyze/base64")
    async def analyze_base64(request: Request, payload: dict[str, Any]):
        """JSON variant for n8n / MCP / extensions.

        Body: {"image_base64": "...", "filename": "photo.jpg", "memo": "...",
               "markets": ["PH","TW"], "purpose": "personal"}
        """
        image_b64 = str(payload.get("image_base64") or "")
        if not image_b64:
            raise UploadError("missing_image", "image_base64 is required.")
        if image_b64.startswith("data:"):
            image_b64 = image_b64.split(",", 1)[-1]
        try:
            data = base64.b64decode(image_b64, validate=True)
        except (binascii.Error, ValueError) as exc:
            raise UploadError("invalid_base64", "image_base64 is not valid base64.") from exc
        markets = payload.get("markets") or ["PH", "TW", "EU"]
        return await _run_analysis(
            settings=request.app.state.settings,
            store=request.app.state.store,
            pipeline=request.app.state.pipeline,
            data=data,
            filename=str(payload.get("filename") or "photo.jpg"),
            content_type="application/octet-stream",
            memo=str(payload.get("memo") or ""),
            markets_raw=",".join(markets) if isinstance(markets, list) else str(markets),
            purpose_raw=str(payload.get("purpose") or "personal"),
        )

    # -- analysis: live stream ---------------------------------------------
    @app.post("/api/analyze/stream")
    async def analyze_stream(
        request: Request,
        photo: UploadFile | None = File(None, description="jpg / jpeg / png / webp"),
        memo: str = Form("", description="Situation memo, 2–600 characters"),
        markets: str = Form("PH,TW,EU", description="Comma-separated subset of PH,TW,EU"),
        purpose: str = Form("personal", description="personal | tourism | brand | creator"),
    ):
        """Same pipeline as ``/api/analyze``, reported stage by stage as SSE.

        Event stream (``text/event-stream``):
          stream_open → (agent_start → agent_done) × 5 → pipeline_done
        Any failure after the stream opens ends with a single ``error`` event,
        so a browser that already started reading still gets a message.
        """
        cfg: Settings = request.app.state.settings
        try:
            if photo is None:
                raise UploadError("missing_photo", "photo field is required.")
            data = await photo.read(cfg.upload_max_bytes + 1)
            if len(data) > cfg.upload_max_bytes:
                raise UploadError(
                    "file_too_large",
                    f"Photo exceeds the {cfg.upload_max_mb} MB limit.",
                    status_code=413,
                )
            prepared = _prepare_inputs(
                settings=cfg,
                store=request.app.state.store,
                data=data,
                filename=photo.filename,
                content_type=photo.content_type,
                memo=memo,
                markets_raw=markets,
                purpose_raw=purpose,
            )
        except UploadError as exc:
            return StreamingResponse(
                _error_stream(exc.code, exc.message),
                media_type=SSE_MEDIA_TYPE,
                headers=SSE_HEADERS,
            )

        return StreamingResponse(
            _stream_analysis(
                settings=cfg,
                store=request.app.state.store,
                pipeline=request.app.state.pipeline,
                prepared=prepared,
            ),
            media_type=SSE_MEDIA_TYPE,
            headers=SSE_HEADERS,
        )

    # -- reports ----------------------------------------------------------
    @app.get("/api/report/{session_id}")
    async def report_json(request: Request, session_id: str, download: int = 0):
        session = request.app.state.store.get(session_id)
        if not session.report_json_path.exists():
            return _error("report_not_found", "No report exists for this session yet.", 404)
        payload = json.loads(session.report_json_path.read_text(encoding="utf-8"))
        headers = {}
        if download:
            headers["Content-Disposition"] = content_disposition(
                f"previs-{payload['meta']['report_id']}.json"
            )
        return JSONResponse(content={"ok": True, "report": payload}, headers=headers)

    @app.get("/api/report/{session_id}/markdown", response_class=PlainTextResponse)
    async def report_markdown(request: Request, session_id: str, download: int = 1):
        session = request.app.state.store.get(session_id)
        if not session.report_md_path.exists():
            return _error("report_not_found", "No Markdown report exists for this session yet.", 404)
        text = session.report_md_path.read_text(encoding="utf-8")
        headers = {"Cache-Control": "no-store"}
        if download:
            headers["Content-Disposition"] = content_disposition(f"previs-{session_id[:8]}.md")
        return PlainTextResponse(text, media_type="text/markdown; charset=utf-8", headers=headers)

    @app.get("/api/preview/{session_id}")
    async def preview(request: Request, session_id: str):
        session = request.app.state.store.get(session_id)
        if not session.preview_path.exists():
            return _error("preview_not_found", "Preview is not available for this session.", 404)
        return FileResponse(
            session.preview_path,
            media_type="image/jpeg",
            headers={"Cache-Control": "no-store", "Content-Disposition": "inline"},
        )

    @app.delete("/api/session/{session_id}")
    async def delete_session(request: Request, session_id: str):
        if not TOKEN_RE.match(session_id or ""):
            return _error("invalid_session", "Session id is not valid.", 404)
        removed = request.app.state.store.delete(session_id)
        if not removed:
            return _error("session_not_found", "That session was already gone.", 404)
        return {"ok": True, "deleted": True}

    # -- metadata ---------------------------------------------------------
    @app.get("/api/agents")
    async def agents(request: Request):
        return {
            "ok": True,
            "engine": request.app.state.settings.engine,
            "pipeline": "sequential",
            "agents": request.app.state.pipeline.agent_manifest,
            "contracts": {
                "request": "multipart/form-data: photo, memo, markets (csv), purpose",
                "response": "AnalyzeResponse {session_id, report_id, report, markdown, urls}",
                "json_schema": "/api/schema/report",
            },
        }

    @app.get("/api/schema/report")
    async def schema():
        return JSONResponse(content=AnalysisReport.model_json_schema())

    @app.get("/api/health")
    async def health(request: Request):
        cfg: Settings = request.app.state.settings
        return {
            "ok": True,
            "status": "healthy",
            "version": __version__,
            "engine": cfg.engine,
            "uptime_sec": round(time.time() - request.app.state.started_at, 1),
            "sessions": request.app.state.store.stats()["sessions"],
            "limits": {
                "upload_max_mb": cfg.upload_max_mb,
                "image_max_pixels": cfg.image_max_pixels,
                "memo_max_chars": MAX_MEMO_CHARS,
                "session_ttl_minutes": cfg.session_ttl_minutes,
                "min_stage_ms": cfg.min_stage_ms,
            },
            "privacy": {
                "exif_stripped": cfg.strip_exif,
                "pii_masking": cfg.mask_pii,
                "session_cleanup": "periodic sweep + shutdown purge",
            },
        }

    return app


# --------------------------------------------------------------------------- #
# helpers
# --------------------------------------------------------------------------- #
def _parse_markets(raw: str) -> list[Market]:
    parts = [p.strip().upper() for p in (raw or "").split(",") if p.strip()]
    valid = {p for p in parts if p in {"PH", "TW", "EU"}}
    if not valid:
        valid = {"PH", "TW", "EU"}
    return [Market(code) for code in ("PH", "TW", "EU") if code in valid]


def _parse_purpose(raw: str) -> Purpose:
    try:
        return Purpose((raw or "personal").strip().lower())
    except ValueError:
        return Purpose.PERSONAL


def _validate_memo(memo: str) -> str:
    text = (memo or "").strip()
    if len(text) < MIN_MEMO_CHARS:
        raise UploadError("memo_too_short", f"Write at least {MIN_MEMO_CHARS} characters of situation memo.")
    if len(text) > MAX_MEMO_CHARS:
        raise UploadError(
            "memo_too_long",
            f"Memo is {len(text)} characters; the limit is {MAX_MEMO_CHARS}.",
            status_code=413,
        )
    return text


def _security_evidence(settings: Settings, validated, masked_entities: list[str]) -> dict[str, Any]:
    return {
        "upload": {
            "allowed_extensions": sorted(ALLOWED_EXTENSIONS),
            "magic_bytes": True,
            "source_format": validated.source_format,
            "bytes_in": validated.bytes_in,
            "size_limit_mb": settings.upload_max_mb,
            "pixel_limit": settings.image_max_pixels,
            "reencoded": True,
            "exif_forwarded": False,
            "source_exif": validated.exif_present,
            "source_gps": validated.gps_present,
        },
        "session": {
            "isolated": True,
            "dir_mode": "0700",
            "ttl_minutes": settings.session_ttl_minutes,
            "cleanup": (
                f"periodic sweep every {settings.cleanup_interval_seconds}s, "
                "explicit delete endpoint, shutdown purge"
            ),
        },
        "masking": {"enabled": settings.mask_pii, "entities": masked_entities},
        "web": {
            "xss_rendering": (
                "Jinja2 autoescape for the template; dashboard renders all user/agent text with "
                "textContent only; no innerHTML, no inline handlers"
            ),
            "csp": CSP,
        },
        "logging": {
            "masked": "user memo masked and truncated before any log line; no photo bytes logged"
        },
    }


async def _run_analysis(
    *,
    settings: Settings,
    store: SessionStore,
    pipeline: Pipeline,
    data: bytes,
    filename: str | None,
    content_type: str | None,
    memo: str,
    markets_raw: str,
    purpose_raw: str,
):
    prepared = _prepare_inputs(
        settings=settings,
        store=store,
        data=data,
        filename=filename,
        content_type=content_type,
        memo=memo,
        markets_raw=markets_raw,
        purpose_raw=purpose_raw,
    )
    try:
        result = pipeline.run(
            photo=prepared.photo_signals,
            memo=prepared.masked_memo,
            markets=prepared.markets,
            purpose=prepared.purpose,
            security_evidence=prepared.security_evidence,
            masked_entities=prepared.masked_entities,
        )
        payload = _persist(store, prepared, result)
        return JSONResponse(
            content={"ok": True, **payload},
            headers={"Cache-Control": "no-store"},
        )
    except Exception:
        store.delete(prepared.session.token)
        raise


@dataclass
class _PreparedInput:
    """Everything the pipeline needs, plus the session it will be stored in."""

    session: Session
    masked_memo: str
    masked_entities: list[str]
    markets: list[Market]
    purpose: Purpose
    photo_signals: PhotoSignals
    validated: ValidatedPhoto
    security_evidence: dict[str, Any]


def _prepare_inputs(
    *,
    settings: Settings,
    store: SessionStore,
    data: bytes,
    filename: str | None,
    content_type: str | None,
    memo: str,
    markets_raw: str,
    purpose_raw: str,
) -> _PreparedInput:
    """Validate the upload, strip what must not reach an agent, open a session."""
    text = _validate_memo(memo)
    markets = _parse_markets(markets_raw)
    purpose = _parse_purpose(purpose_raw)

    validated = validate_upload(filename, content_type, data, settings)
    masked_memo, masked_entities = mask_pii(text) if settings.mask_pii else (text, [])

    metrics = analyze_photo(validated.image)
    photo_signals = PhotoSignals(
        **metrics,
        source_format=validated.source_format,
        exif_present=validated.exif_present,
        gps_stripped=settings.strip_exif,
        bytes_in=validated.bytes_in,
        sha256_12=validated.sha256_12,
    )

    session = store.create()
    store.write_photo(session, validated.sanitized_bytes)
    return _PreparedInput(
        session=session,
        masked_memo=masked_memo,
        masked_entities=masked_entities,
        markets=markets,
        purpose=purpose,
        photo_signals=photo_signals,
        validated=validated,
        security_evidence=_security_evidence(settings, validated, masked_entities),
    )


def _persist(store: SessionStore, prepared: _PreparedInput, result: PipelineResult) -> dict[str, Any]:
    """Write the report into the session folder and return the URL payload."""
    session = prepared.session
    store.write_json(session, result.report.model_dump(mode="json"))
    store.write_text(session, result.markdown)
    return {
        "session_id": session.token,
        "report_id": result.report_id,
        "report": result.report.model_dump(mode="json"),
        "markdown": result.markdown,
        "json_url": f"/api/report/{session.token}",
        "markdown_url": f"/api/report/{session.token}/markdown",
        "preview_url": f"/api/preview/{session.token}",
    }


_STREAM_END = object()


def _next_step(iterator: Iterator[dict[str, Any]]) -> Any:
    """Pull one pipeline step in a worker thread.

    Returning a sentinel instead of letting StopIteration escape keeps asyncio
    from turning the end of a sync generator into a TypeError.
    """
    try:
        return next(iterator)
    except StopIteration:
        return _STREAM_END


async def _error_stream(code: str, message: str) -> AsyncIterator[str]:
    yield _sse("error", {"code": code, "message": message})


async def _stream_analysis(
    *,
    settings: Settings,
    store: SessionStore,
    pipeline: Pipeline,
    prepared: _PreparedInput,
) -> AsyncIterator[str]:
    """Run the real pipeline and emit one SSE event per agent as it finishes.

    ``MIN_STAGE_MS`` only paces the *events*: each agent's measured time is
    reported in ``ms`` exactly as measured, the extra wait is counted separately
    in ``paced_ms``, and both are repeated in ``pipeline_done`` so the screen can
    say "표시 페이싱 600ms/단계 · 실제 실행 Xms". Stream runs never read the report
    cache, so every stage really executes on every run.
    """
    started = time.perf_counter()
    min_stage_ms = max(0, settings.min_stage_ms)
    session_token = prepared.session.token
    completed = False
    result: PipelineResult | None = None

    try:
        yield _sse(
            "stream_open",
            {
                "total": len(pipeline.agents),
                "engine": settings.engine,
                "min_stage_ms": min_stage_ms,
                "agents": [step["id"] for step in pipeline.agent_manifest],
            },
        )

        steps = pipeline.iter_run(
            photo=prepared.photo_signals,
            memo=prepared.masked_memo,
            markets=prepared.markets,
            purpose=prepared.purpose,
            security_evidence=prepared.security_evidence,
            masked_entities=prepared.masked_entities,
            use_cache=False,
        )

        while True:
            step = await asyncio.to_thread(_next_step, steps)
            if step is _STREAM_END:
                break
            kind = step["event"]
            if kind == "agent_start":
                yield _sse(
                    "agent_start",
                    {
                        "index": step["index"],
                        "total": step["total"],
                        "agent_id": step["agent_id"],
                        "persona": step["persona"],
                        "stage": step["stage"],
                        "t_ms": int((time.perf_counter() - started) * 1000),
                    },
                )
            elif kind == "agent_done":
                paced_ms = max(0, min_stage_ms - int(step["ms"]))
                if paced_ms:
                    await asyncio.sleep(paced_ms / 1000)
                yield _sse(
                    "agent_done",
                    {
                        "index": step["index"],
                        "total": step["total"],
                        "agent_id": step["agent_id"],
                        "ms": int(step["ms"]),
                        "paced_ms": paced_ms,
                        "digest": step["digest"],
                        "t_ms": int((time.perf_counter() - started) * 1000),
                    },
                )
            elif kind == "pipeline_done":
                result = step["result"]
                break

        if result is None:  # pragma: no cover - defensive
            raise RuntimeError("pipeline finished without a result")

        payload = _persist(store, prepared, result)
        completed = True
        stream_ms = int((time.perf_counter() - started) * 1000)
        yield _sse(
            "pipeline_done",
            {
                "session_id": payload["session_id"],
                "report_id": payload["report_id"],
                "json_url": payload["json_url"],
                "markdown_url": payload["markdown_url"],
                "preview_url": payload["preview_url"],
                "total_ms": result.report.meta.total_ms,
                "stream_ms": stream_ms,
                "min_stage_ms": min_stage_ms,
                "cache_hit": result.report.meta.cache_hit,
                "runs": [
                    {"agent": run.agent, "ms": run.duration_ms}
                    for run in result.report.meta.runs
                ],
            },
        )
    except Exception:
        logger.exception("stream run failed for session %s", session_token[:8])
        yield _sse(
            "error",
            {
                "code": "pipeline_error",
                "message": "실행 중 오류가 발생했습니다. 세션은 정리되었습니다. 잠시 뒤 다시 시도해 주세요.",
            },
        )
    finally:
        if not completed:
            store.delete(session_token)


app = create_app()
