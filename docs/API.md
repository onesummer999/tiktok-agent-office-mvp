# API Reference

Base URL: `http://127.0.0.1:8787`

All `/api/*` responses are JSON except the Markdown endpoint (`text/markdown`)
and the preview (`image/jpeg`). Errors share one envelope:

```json
{ "ok": false, "error": { "code": "file_too_large", "message": "Photo exceeds the 8 MB limit." } }
```

| Status | Code examples |
| --- | --- |
| 400 | `unsupported_extension`, `unsupported_mime`, `extension_mismatch`, `invalid_image`, `invalid_base64`, `memo_too_short`, `empty_file` |
| 404 | `session_not_found`, `session_expired`, `invalid_session`, `report_not_found` |
| 413 | `file_too_large`, `payload_too_large`, `memo_too_long`, `image_too_large` |
| 422 | `invalid_request` |

---

## `POST /api/analyze`

`multipart/form-data`

| Field | Type | Required | Notes |
| --- | --- | --- | --- |
| `photo` | file | yes | `.jpg`, `.jpeg`, `.png`, `.webp`; magic bytes must match |
| `memo` | string | yes | 2–600 characters; PII is masked before agents run |
| `markets` | string | no | CSV subset of `PH,TW,EU` (default all) |
| `purpose` | string | no | `personal` (default), `tourism`, `brand`, `creator` |

```bash
curl -X POST http://127.0.0.1:8787/api/analyze \
  -F "photo=@docs/images/sample-input.jpg" \
  -F "memo=퇴근하고 편의점에서 라면 먹는 중" \
  -F "markets=PH,TW,EU" \
  -F "purpose=personal"
```

Response (truncated):

```json
{
  "ok": true,
  "session_id": "bUDKn1aEfUt_gxfwThKe5bZqkKmEF_oa",
  "report_id": "pvr_23b412023f84",
  "report": {
    "meta": {
      "report_id": "pvr_23b412023f84",
      "created_at": "2026-12-09T06:41:12+00:00",
      "engine": "rule-based",
      "app_version": "1.0.0",
      "markets": ["PH", "TW", "EU"],
      "purpose": "personal",
      "input": { "memo_masked": "...", "photo": { "light_profile": "...", "palette": [] } },
      "runs": [
        { "agent": "discovery", "duration_ms": 1, "est_tokens_in": 812, "est_tokens_out": 1680 }
      ],
      "total_ms": 4,
      "llm_cost_usd": 0.0,
      "cache_hit": false
    },
    "discovery": { "...": "DiscoveryOutput" },
    "video": { "...": "VideoOutput" },
    "writer": { "...": "WriterOutput" },
    "finance": { "...": "FinanceOutput" },
    "legal_security": { "...": "LegalSecurityOutput" }
  },
  "markdown": "# Previs Report · ...",
  "json_url": "/api/report/{session_id}",
  "markdown_url": "/api/report/{session_id}/markdown",
  "preview_url": "/api/preview/{session_id}"
}
```

The full schema is served at [`GET /api/schema/report`](#get-apischemareport).

---

## `POST /api/analyze/base64`

JSON body, for n8n / MCP / a Chrome extension. `data:` URL prefixes are accepted.

```json
{
  "image_base64": "iVBORw0KGgo...",
  "filename": "photo.jpg",
  "memo": "퇴근하고 편의점에서 라면 먹는 중",
  "markets": ["PH", "TW"],
  "purpose": "creator"
}
```

Response is identical to `/api/analyze`.

---

## `GET /api/report/{session_id}`

Returns the stored report (the same object as `POST` returns under `report`).
`?download=1` adds `Content-Disposition: attachment`.

```json
{ "ok": true, "report": { "meta": {}, "discovery": {}, "...": "..." } }
```

## `GET /api/report/{session_id}/markdown`

Returns `text/markdown; charset=utf-8`. `?download=1` (default) sets an
attachment filename; `?download=0` renders inline.

## `GET /api/preview/{session_id}`

The sanitised, re-encoded preview JPEG (`Cache-Control: no-store`).

## `DELETE /api/session/{session_id}`

Deletes the session folder immediately.

```json
{ "ok": true, "deleted": true }
```

---

## `GET /api/agents`

```json
{
  "ok": true,
  "engine": "rule-based",
  "pipeline": "sequential",
  "agents": [
    { "id": "discovery", "persona": "0.3s Ontology Analyst", "stage": "scene ontology + hook timeline" },
    { "id": "video", "persona": "10-year TikTok Director", "stage": "runtime decision + directing sheet" },
    { "id": "writer", "persona": "30-year Global Storyteller", "stage": "4-cut webtoon + short-form previs script" },
    { "id": "finance", "persona": "Revenue & Token Strategist", "stage": "hook/wow + OSMU + monetisation + token plan" },
    { "id": "legal_security", "persona": "Compliance & Security Auditor", "stage": "security audit + legal checklist" }
  ],
  "contracts": {
    "request": "multipart/form-data: photo, memo, markets (csv), purpose",
    "response": "AnalyzeResponse {session_id, report_id, report, markdown, urls}",
    "json_schema": "/api/schema/report"
  }
}
```

## `GET /api/schema/report`

Pydantic-generated JSON Schema for `AnalysisReport`. Use it to generate clients,
or to validate webhook payloads in n8n.

## `GET /api/health`

```json
{
  "ok": true,
  "status": "healthy",
  "version": "1.0.0",
  "engine": "rule-based",
  "uptime_sec": 12.4,
  "sessions": 1,
  "limits": {
    "upload_max_mb": 8,
    "image_max_pixels": 24000000,
    "memo_max_chars": 600,
    "session_ttl_minutes": 30
  },
  "privacy": {
    "exif_stripped": true,
    "pii_masking": true,
    "session_cleanup": "periodic sweep + shutdown purge"
  }
}
```

---

## Report object (top level)

| Key | Contents |
| --- | --- |
| `meta` | report id, timestamp, engine, markets, purpose, `InputSignals` (masked memo + photo measurements), per-agent runs, total ms, cost, `cache_hit` |
| `discovery` | scene category, ontology, 2 reference patterns, hook timeline, curiosity keywords, narrative load, runtime range, IP flags |
| `video` | runtime, BPM, 8 cuts, rhythm map, camera grammar, kit, checklist |
| `writer` | logline, story core, 4 panels, 5-beat script with PH/TW/EU lines, localisation notes, do-not-say |
| `finance` | hook/wow point, 5 OSMU scenarios, 4 monetisation points, 5 token techniques, token ledger |
| `legal_security` | 11 security checks, PII report, 13 legal items, per-market compliance, 7-step gate, disclaimer |

## Notes

- `session_id` is a URL-safe token (24 bytes of entropy). It is the only handle
  needed for the report; treat it as a secret in a shared machine.
- Reports expire with the session (default 30 min) and are purged on shutdown.
- No endpoint makes an outbound network request.
