<div align="center">

# Local → Global Previs

**One photo + one situation memo → a shootable 9:16 conti, a 4-cut webtoon, a monetisation plan and a PH/TW/EU compliance gate.**

Five sequential agents read a Korean daily-life photo the way a short-form team would: they find the 0.3-second hook, decide the runtime, write the cuts, price the attention, and stop you from publishing something you should not.

[![Python](https://img.shields.io/badge/Python-3.12%2B-3776AB?style=flat-square&logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115%2B-009688?style=flat-square&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![Multi-Agent](https://img.shields.io/badge/Multi--Agent-5%20sequential-7bf1c0?style=flat-square)](#agent-roster)
[![No Render](https://img.shields.io/badge/No--Render%20%2F%20Low--Token-text--only-8ea6ff?style=flat-square)](#why-this-project)
[![License](https://img.shields.io/badge/License-MIT-e9eef7?style=flat-square)](LICENSE)

**English** | [한국어](README_KR.md)

<img src="docs/images/dashboard.png" alt="Dashboard: photo upload, memo, and the five-agent report" width="100%">

</div>

---

## Why This Project?

Most "AI video" tools start by renting a render API. This one starts with the **frame you already have**.

| What others do | What this project does |
| --- | --- |
| Generate a video you cannot legally publish | Generate a **previs**: conti, cut sheet, script, money, and the legal gate — all text |
| Prompt → generic clip | **Photo measurements + memo** → a scene ontology tied to that exact frame |
| One language, one market | Localised hooks for **Philippines, Taiwan, Europe** (Taglish, Traditional Chinese, dry English) |
| "Make it viral" | **0.3-second hook timeline** with visual stimulus, emotion shift, curiosity trigger, transition |
| A model bill per run | **Deterministic offline engine**: 5 agents, ~4 ms, **$0.00** per run |

Concretely, from a single convenience-store photo and one memo line it produces:

- **0.3 s ontology analysis** — what the frame *is* culturally, what tension it carries, what payoff it promises.
- **A directing sheet** — total runtime decided from narrative load, 8 cuts with tilt / zoom / POV shift, beat-synced rhythm, diegetic audio per cut.
- **A 4-cut webtoon + short-form script** — panel layouts, dialogue ≤ 8 words, narration, localised one-liners per market.
- **Money and tokens** — hook/wow point, five OSMU paths, four monetisation points, and a token ledger measured from the actual run.
- **A security & legal report** — 11 controls asserted with evidence, 13 legal items across PH/TW/EU, and a 7-step pre-publish gate.

No Sora, no paid API, no rendering. Just the part that decides whether the shoot is worth doing.

---

## System Architecture

```mermaid
flowchart LR
    A["📷 Photo + 📝 Situation memo"] --> B["FastAPI · /api/analyze<br/>extension + magic-byte check<br/>EXIF/GPS stripped · PII masked<br/>per-session 0700 folder"]
    B --> C1["01 Discovery<br/>0.3s ontology analyst"]
    C1 --> C2["02 Video<br/>10-year TikTok director"]
    C2 --> C3["03 Writer<br/>30-year global storyteller"]
    C3 --> C4["04 Finance<br/>revenue & token strategist"]
    C4 --> C5["05 Legal-Security<br/>compliance & security auditor"]
    C5 --> D["9:16 conti · 4-cut webtoon<br/>monetisation + security report"]
    D --> E1["report.json"]
    D --> E2["report.md"]
    D --> E3["REST / JSON<br/>n8n · MCP · extension"]

    style A fill:#161a24,stroke:#7bf1c0,color:#e9eef7
    style D fill:#161a24,stroke:#8ea6ff,color:#e9eef7
```

<details>
<summary>Module view</summary>

```mermaid
flowchart TB
    subgraph HTTP["src/main.py"]
        R1["GET /"]
        R2["POST /api/analyze"]
        R3["POST /api/analyze/base64"]
        R4["GET /api/report/{id} · /markdown"]
        R5["GET /api/agents · /api/schema/report"]
    end
    subgraph PIPE["src/pipeline.py"]
        P1["sequential runner<br/>timing · token ledger · hash cache"]
    end
    subgraph AGENTS["src/agents/"]
        A1["discovery.py"]
        A2["video.py"]
        A3["writer.py"]
        A4["finance.py"]
        A5["legal_security.py"]
    end
    subgraph CORE["src/"]
        K["knowledge/<br/>scenes · patterns · markets · lexicon"]
        S["schemas.py<br/>typed contracts"]
        U["utils/<br/>security · session · imaging · text"]
        M["renderers/markdown.py"]
    end
    R2 --> P1 --> A1 --> A2 --> A3 --> A4 --> A5
    R3 --> P1
    A1 & A2 & A3 & A4 & A5 --> S
    A1 & A2 & A3 --> K
    A4 & A5 --> U
    A5 --> M
```
</details>

**Design rule:** an agent is a pure function of the accumulated context. Same photo + memo + markets → byte-identical ontology, cuts and scripts. No temperature, no drift, no bill.

---

## Agent Roster

| # | Persona | Core analysis criteria | Deliverables |
| --- | --- | --- | --- |
| 01 | **0.3s Ontology Analyst** | Scene classification from memo + photo signals (light, palette, edges, composition); cultural point vs. tourist cliché; tension → payoff; reference **structure** only | Scene ontology · 2 reference patterns + guardrails · 0.3 s hook timeline · 2–3 curiosity keywords per market · `narrative_load` · runtime range |
| 02 | **10-Year TikTok Director** | Runtime from narrative load; hook = cut 1; one change per cut (size *or* axis); required tilt / zoom / POV shift; loopable last frame | Total runtime, 7–9 cuts with shot size, camera move, angle, action, transition, rhythm, diegetic audio, on-screen text, director note · kit list · shooting checklist |
| 03 | **30-Year Global Storyteller** | Four panels: curiosity → recognition → turn → payoff; dialogue ≤ 8 words; written-not-translated localisation | Logline · story core · 4 webtoon panels · 5-beat timecoded script · PH/TW/EU lines · continuity + "do not say" |
| 04 | **Revenue & Token Strategist** | Hook/Wow points from the actual cut sheet; reuse before new shoot; measured tokens, not guesses | 5 OSMU scenarios · 4 monetisation points with risk · 5 token techniques · token ledger · 3 priority actions |
| 05 | **Compliance & Security Auditor** | Every "pass" needs evidence from this request; structure vs. expression; market law + sensitivity | 11 security controls · PII report · 13 legal items (pass / action-required / review) · per-market compliance · 7-step pre-publish gate |

Each agent has a reference system prompt in [`prompts/`](prompts/) — useful for auditing behaviour or for wiring an optional LLM adapter. The shipped engine does not call a model.

---

## Quick Start

**1 · Clone**

```bash
git clone https://github.com/onesummer999/local-to-global-previs.git
cd local-to-global-previs
```

**2 · Copy the environment template**

```bash
cp .env.example .env
```

**3 · Install dependencies** (Python 3.12+, virtualenv recommended)

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

**4 · Run and open the dashboard**

```bash
uvicorn src.main:app --host 127.0.0.1 --port 8787
```

Open **http://127.0.0.1:8787**, drop a photo, write one line, press **프리비즈 생성**.

> First time? Use [`docs/images/sample-input.jpg`](docs/images/sample-input.jpg) with the memo below to reproduce the example.

---

## Live Example

<details>
<summary><strong>Input — one photo + one memo (click to expand)</strong></summary>

| | |
| --- | --- |
| Photo | [`docs/images/sample-input.jpg`](docs/images/sample-input.jpg) — 1080×1440, warm counter light, steam, cup ramen, triangle kimbap, no faces, no readable brand |
| Memo | `퇴근하고 편의점에서 컵라면 끓여 먹는 중. 옆자리 공시생이 삼각김밥 먹고 있음.` |
| Markets | `PH`, `TW`, `EU` |
| Purpose | `personal` |
| API call | `POST /api/analyze` (multipart: `photo`, `memo`, `markets`, `purpose`) |

</details>

<details>
<summary><strong>Agent 01 · Discovery</strong></summary>

```json
{
  "scene_category": "convenience_store",
  "scene_category_ko": "24시 편의점",
  "category_confidence": 0.86,
  "narrative_load": "medium",
  "suggested_runtime_range": [21, 30],
  "ontology": {
    "core_object": "cup ramen",
    "cultural_point": "The 24-hour convenience store is Korea's open-all-night living room: a single-serving ritual of cup ramen, triangle kimbap and banana milk, eaten standing at a window counter.",
    "tension": "a meal that costs almost nothing but still feels like a ritual",
    "payoff": "a receipt that totals a full meal in pocket change",
    "universal_emotion": "Recognition, not spectacle — the quiet competence of getting through an ordinary day.",
    "localisation_bridge": "Manila runs on 24/7 convenience stores too, but the self-cook ramen station turns a purchase into a tiny performance."
  },
  "reference_patterns": ["Paradox Claim", "Timestamp Tension"],
  "hook_window_sec": 1.5
}
```

Opening timeline (0.3 s slices):

| t (s) | Visual stimulus | Emotion shift | Curiosity trigger | Transition |
| --- | --- | --- | --- | --- |
| 0.0–0.3 | on-screen claim contradicts the frame: *'cup ramen' — that's the whole dinner?* | sceptical → hooked | That can't be right | hard cut on text pop |
| 0.3–0.6 | the contradiction is held; nothing is explained for one beat | hooked → impatient | Prove it | static, no movement |
| 0.6–0.9 | one physical detail proves the claim: the lid, the count, the steam | impatient → convinced | There it is | snap zoom 1.4× |
| 0.9–1.2 | the detail is held next to the claim, never explained in voice | convinced → amused | Okay, that's real | cut on the detail |
| 1.2–1.5 | re-frame the first image: the paradox is now obvious | amused → sharing | I have to send this | match cut to opening frame |

</details>

<details>
<summary><strong>Agent 02 · Directing sheet</strong></summary>

**24 s · 8 cuts · 104 BPM · 9:16 · 30 fps**

| # | Time | Dur | Shot | Camera move | Angle / composition | Transition | Audio |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 0.0–1.5 | 1.5 s | macro insert | micro push-in 1.15× | centre-weighted, object fills 70% of frame | cut in from black, 2 frames | steam hiss |
| 2 | 1.5–4.4 | 2.9 s | wide-medium | tilt up 30° from hands | symmetrical, window centred | hard cut on movement | plastic lid click |
| 3 | 4.4–7.8 | 3.4 s | insert | slow zoom 1.0× → 1.3× | eye-level macro, 30 cm | match cut on action | microwave beep |
| 4 | 7.8–11.6 | 3.8 s | over-the-shoulder | handheld drift 5 cm, 90° arc | profile, hands central | speed ramp 1.0× → 1.6× | door chime |
| 5 | 11.6–15.4 | 3.8 s | POV / CU hands | POV shift: eye-level → table-level | lens 30 cm from hands | whip pan 120° then lock | steam hiss |
| 6 | 15.4–19.2 | 3.8 s | CU | slow push-in 1.1× | three-quarter profile, 50 cm | soft hard cut | lid click |
| 7 | 19.2–22.1 | 2.9 s | top-down CU | pull-back 2 steps + tilt down | plate centred | hold, then cut to loop frame | microwave beep |
| 8 | 22.1–24.0 | 1.9 s | wide | match cut to frame 1 | same framing as cut 1 | seamless loop | room tone |

</details>

<details>
<summary><strong>Agent 03 · 4-cut webtoon & script</strong></summary>

**Logline** — a person turns cup ramen into a small ceremony in 24-hour convenience store — the story is not the object but the quiet competence of getting through an ordinary day.

| Panel | Layout | Dialogue | Subtitle (EN) | Sound |
| --- | --- | --- | --- | --- |
| 1 | full-width 3:4, 8% gutter | *Ano 'yan?* | 24-hour convenience store — evening. | steam hiss |
| 2 | two-row split (40/60) | *Ang galing!* | Step one: cup ramen. | plastic lid click |
| 3 | wide letterbox + caption band | *Sulit!* | Then the part nobody films: a meal that costs almost nothing but still feels like a ritual. | microwave beep |
| 4 | full-bleed closing panel | *Sana all.* | a receipt that totals a full meal in pocket change | door chime |

Localised lines in the short-form script:

| Beat | PH | TW | EU |
| --- | --- | --- | --- |
| hook | Ano 'yan? | 這是什麼？ | Wait — what is that? |
| build | Ang galing! | 太扯了吧 | This is not what I expected. |
| turn | Sulit! | 也太便宜 | €2 for all of this? |
| payoff | Ang sarap! | 看起來超好吃 | That looks unreal. |
| loop | Tara, try natin. | 下次一起去 | Save this for Seoul. |

</details>

<details>
<summary><strong>Agent 04 · Money & tokens</strong></summary>

| Metric | Value |
| --- | --- |
| Hook point | `0.00–1.5s · macro insert, micro push-in 1.15× · trigger: "That can't be right"` |
| Wow point | `19.2s · the completed state — held 2.9s after the beat` |
| OSMU | Shorts/TikTok 9:16 · IG carousel 4 cards · 4-cut webtoon 1080×4320 · Threads 5-post · PH travel guide |
| Measured input tokens | 5,860 |
| Measured output tokens | 5,236 |
| Context not re-sent | 37,138 chars vs. a naive hand-off |
| Actual cost | **$0.0000** (offline engine) |
| Hosted-model equivalent | ~$0.0040 / run at $0.15 · $0.60 per M tokens |

</details>

<details>
<summary><strong>Agent 05 · Security & legal</strong></summary>

| Security control | Status |
| --- | --- |
| Extension + MIME + magic-byte allowlist | pass |
| Size and pixel caps (decompression-bomb guard) | pass |
| EXIF / GPS stripping by re-encode | pass |
| Generated filenames (no client path input) | pass |
| Per-session temp folder isolation (0700) | pass |
| Auto-cleanup of expired sessions | pass |
| PII masking in inputs and reports | pass |
| XSS defence in the dashboard | pass |
| CSP + security headers | pass |
| Log hygiene | pass |
| Report body free of paths and session tokens | pass |

Legal: **4 action-required** (signboard/trademark, music, fonts, platform policy), **5 human-review** (portrait rights, ad disclosure, minors, AI transparency, cultural sensitivity), **4 pass** (structure borrowing, idol IP, price/health claims, data protection).

> Checklist generated from market profiles and the app's live security configuration. Not legal advice.

</details>

---

## Project Structure

```text
local-to-global-previs/
├── src/
│   ├── main.py                 FastAPI app, dashboard, upload + report endpoints
│   ├── pipeline.py             sequential runner, timing, token ledger, hash cache
│   ├── schemas.py              Pydantic contracts (also served as JSON Schema)
│   ├── config.py               env-driven settings
│   ├── agents/
│   │   ├── base.py             AgentContext / Agent interface
│   │   ├── discovery.py        0.3s ontology analyst
│   │   ├── video.py            10-year TikTok director
│   │   ├── writer.py           30-year global storyteller
│   │   ├── finance.py          revenue & token strategist
│   │   └── legal_security.py   compliance & security auditor
│   ├── knowledge/              15 Korean scenes · 8 viral structures · 3 markets · lexicon
│   ├── utils/                  security, session, imaging, text
│   └── renderers/markdown.py   report exporter
├── prompts/                    five reference system prompts
├── templates/ static/          dashboard (autoescape + textContent-only rendering + CSP)
├── docs/
│   ├── ARCHITECTURE.md  API.md
│   └── images/                architecture.png · social-preview.png · dashboard.png · sample-input.jpg
├── tests/                      51 pytest tests (API, agents, security)
├── scripts/                    asset generators (Pillow only)
├── requirements.txt  requirements-dev.txt  pyproject.toml
├── .env.example  .gitignore  LICENSE  CONTRIBUTING.md
├── README.md  README_KR.md
```

---

## API in 30 seconds

```bash
# multipart
curl -X POST http://127.0.0.1:8787/api/analyze \
  -F "photo=@my_photo.jpg" \
  -F "memo=퇴근하고 편의점에서 라면 먹는 중" \
  -F "markets=PH,TW,EU" \
  -F "purpose=personal"

# JSON / base64 (n8n, MCP, Chrome extension)
curl -X POST http://127.0.0.1:8787/api/analyze/base64 \
  -H "Content-Type: application/json" \
  -d '{"image_base64":"...","filename":"photo.jpg","memo":"...","markets":["PH","TW"]}'
```

| Endpoint | Purpose |
| --- | --- |
| `POST /api/analyze` | photo + memo → full report (JSON + Markdown inline) |
| `POST /api/analyze/base64` | same, JSON body with base64 image |
| `GET /api/report/{id}` | report JSON (`?download=1`) |
| `GET /api/report/{id}/markdown` | Markdown report (`?download=1`) |
| `GET /api/preview/{id}` | sanitised preview JPEG |
| `DELETE /api/session/{id}` | delete the session and its files now |
| `GET /api/agents` | agent manifest (id, persona, stage) |
| `GET /api/schema/report` | JSON Schema of the report |
| `GET /api/health` | liveness, limits, privacy posture |

Full reference: [`docs/API.md`](docs/API.md).

---

## Security & Privacy

| Layer | What happens |
| --- | --- |
| Upload | `.jpg/.jpeg/.png/.webp` + MIME allowlist + magic-byte sniff; size cap before decode; pixel cap 24 MP |
| Metadata | every upload is re-encoded → EXIF, GPS and embedded payloads never reach disk or an agent |
| Files | generated filenames only; one `0700` folder per session; path containment on every lookup |
| Lifecycle | TTL (30 min) + periodic sweep + shutdown purge + `DELETE /api/session/{id}` |
| Text | phone / e-mail / resident ID / card / address / account patterns masked before any agent sees them |
| Web | Jinja2 autoescape, `textContent`-only rendering, no inline handlers, strict CSP, `nosniff`, `DENY`, `no-referrer` |
| Reports | no file paths, no session tokens, no raw memo text — the schema is closed (`extra="forbid"`) |
| Network | binds `127.0.0.1`; no outbound call, no telemetry, no model provider |

Residual risks are stated in every report rather than hidden — see the security table's `residual_risk` column.

---

## Testing

```bash
pip install -r requirements-dev.txt
pytest -q
```

51 tests cover: upload allowlist / mismatch / oversize / tiny / pixel cap, EXIF stripping, PII masking, IP-term boundaries, session isolation + expiry + path traversal, all endpoints, JSON + Markdown generation, cut-sum == runtime, 4 panels, deterministic re-runs, cache hit, and the legal/security status logic.

A live smoke test without pytest (boots uvicorn on a free port, 25 checks, shuts it down):

```bash
python scripts/smoke_test.py
```

Manual equivalent:
uvicorn src.main:app --host 127.0.0.1 --port 8787 &
sleep 2
curl -s -X POST http://127.0.0.1:8787/api/analyze \
  -F "photo=@docs/images/sample-input.jpg" \
  -F "memo=퇴근하고 편의점에서 라면 먹는 중" | head -c 400
kill %1
```

---

## Configuration

Everything is optional; defaults work. See [`.env.example`](.env.example).

| Variable | Default | Meaning |
| --- | --- | --- |
| `PREVIS_HOST` / `PREVIS_PORT` | `127.0.0.1` / `8787` | bind address |
| `PREVIS_UPLOAD_MAX_MB` | `8` | photo size cap |
| `PREVIS_IMAGE_MAX_PIXELS` | `24000000` | decompression-bomb guard |
| `PREVIS_SESSION_TTL_MINUTES` | `30` | temp folder lifetime |
| `PREVIS_CLEANUP_INTERVAL_SECONDS` | `300` | sweep interval |
| `PREVIS_DATA_DIR` | `data` | session root (git-ignored) |
| `PREVIS_MASK_PII` / `PREVIS_STRIP_EXIF` | `true` | privacy switches |
| `PREVIS_ALLOWED_ORIGINS` | empty | CORS for an extension / n8n UI |

---

## Roadmap

- [x] Five sequential agents with typed Pydantic contracts
- [x] Web dashboard with XSS-safe rendering and upload limits
- [x] JSON + Markdown report export
- [x] PH / TW / EU localisation and compliance profiles
- [x] Per-session isolation, TTL cleanup, EXIF strip, PII masking
- [x] Deterministic engine + input-hash cache ($0 per run)
- [x] 51-test suite and JSON Schema endpoint
- [ ] n8n custom node: "Previs" trigger + CS reply automation
- [ ] Chrome extension: right-click a photo → one-click send
- [ ] MCP server wrapper exposing `analyze` as a tool
- [ ] Optional LLM adapter behind the same `Agent` interface (self-hosted only)
- [ ] Webtoon panel layout export (SVG/PSD-friendly)
- [ ] Multi-photo sessions (a day, not a moment)
- [ ] Korean UI / English UI toggle

---

## Limits & Ethics

- The output is **previs**, not a finished video. Nothing is rendered.
- Photo analysis is deliberately aggregate: no face detection, no identity inference, no OCR.
- Celebrity/idol IP is excluded by policy; matches are flagged for removal, never used as material.
- Revenue bands are planning estimates for a new account — not quotes, not guarantees.
- The legal checklist is a checklist. For commercial distribution, have local counsel review the final cut.

---

## Contributing

Issues and pull requests are welcome — see [`CONTRIBUTING.md`](CONTRIBUTING.md). For a repository social preview, upload [`docs/images/social-preview.png`](docs/images/social-preview.png) under **Settings → Social preview**.

## License

MIT — see [`LICENSE`](LICENSE).

<div align="center"><sub>Built for the people who shoot first and render never.</sub></div>
