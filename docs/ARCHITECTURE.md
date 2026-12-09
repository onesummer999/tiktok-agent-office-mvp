# Architecture

## 1. One request, five agents, two artefacts

```text
POST /api/analyze
   │
   ├─ 1. Upload gate           extension · MIME · magic bytes · size · pixels
   ├─ 2. Sanitise              re-encode (EXIF/GPS gone) → session folder (0700)
   ├─ 3. Measure               brightness · contrast · saturation · warmth · edges · palette · light
   ├─ 4. Mask                  phone · e-mail · resident ID · card · address · account
   ├─ 5. Pipeline              discovery → video → writer → finance → legal_security
   └─ 6. Export                report.json · report.md · preview.jpg
```

Each stage is a separate module so it can be tested and replaced on its own:

| Stage | Module | Contract |
| --- | --- | --- |
| Gate + sanitise | `src/utils/security.py` | `validate_upload() -> ValidatedPhoto` |
| Session | `src/utils/session.py` | `SessionStore.create/get/delete/sweep` |
| Measure | `src/utils/imaging.py` | `analyze_photo() -> dict` |
| Mask | `src/utils/security.py` | `mask_pii() -> (text, findings)` |
| Orchestrate | `src/pipeline.py` | `Pipeline.run() -> PipelineResult` |
| Export | `src/renderers/markdown.py` | `render_markdown() -> str` |

## 2. Why sequential (and why typed)

Agents are chained, not parallel: the director cannot choose a runtime before the
analyst has decided the narrative load, and the writer cannot lay out panels
before the cuts exist. Every hand-off is a Pydantic model (`src/schemas.py`)
rather than prose, which gives three properties:

1. **Determinism** — the same photo hash + memo produces the same ontology, cuts and script.
2. **Token discipline** — the next agent receives only the fields it reads; the Finance agent measures the difference (`token_ledger.context_chars_saved`).
3. **Reusability** — the JSON report is the API, so n8n, an MCP tool or a Chrome extension can consume it without scraping the dashboard.

## 3. Determinism

`Pipeline` derives a seed from `sha256(memo + photo hash + markets + engine version)`.
All "creative" choices (which reference pattern, which camera move, which payoff
phrasing) come from `stable_seed()` in `src/utils/text.py`, never from `random`.
That is what makes the input-hash cache safe: a repeat run is the same report,
not a similar one.

## 4. Knowledge instead of a model

The agents' judgement lives in `src/knowledge/`:

- `cultural_points.py` — 15 Korean scene categories with signals, cultural point, tensions, payoffs, visual anchors, per-market angles, keyword sets, capture hints, brand fits and "avoid" rules. Plus `ANCHOR_KO`: Korean surface words → English visual anchors, so `컵라면` becomes `cup ramen` rather than a guess.
- `viral_patterns.py` — 8 structural archetypes (macro mystery, POV entry, paradox claim, sound-first, before/after, three-beat ritual, solo-in-crowd, timestamp tension) with 0.3 s beat skeletons and guardrails.
- `markets.py` — PH / TW / EU profiles: language, caption voice, platforms, monetisation channels, laws, sensitivities, phrase banks.
- `lexicon.py` — time/weather/company/emotion/season modifiers, idol IP exclusions, stopwords.

This is a deliberate trade: no model means no hallucinations, no bill and no
outbound request; it also means the knowledge is the ceiling. Adding a category
is a data edit, not a prompt rewrite.

## 5. Security model

| Threat | Control |
| --- | --- |
| Malicious upload (polyglot, bomb, disguised extension) | extension allowlist, MIME check, magic bytes, size cap pre-decode, pixel cap, re-encode |
| EXIF/GPS leak | every image re-encoded; original bytes never written |
| Path traversal / file disclosure | generated names, token regex, `resolve()` containment, `0700` folders |
| Cross-session leak | one folder per session; IDOR-safe lookups; report URLs are per-session tokens |
| PII in text | masking before any agent, before any log line, before any JSON field |
| XSS through agent output | Jinja2 autoescape, `textContent`-only DOM writes, no `innerHTML`, strict CSP, no inline handlers |
| Data retention | TTL + periodic sweep + shutdown purge + explicit delete |

The Legal-Security agent receives `security_evidence` per request (size caps,
re-encode result, EXIF flags, session TTL, masking entities, CSP string) and
must cite it. It cannot report "pass" without evidence.

## 6. Performance

Measured on the sample: total pipeline 3–6 ms, of which most is JSON
serialisation for the token ledger. Rendering Markdown adds under 1 ms. The
report is ~29 KB of Markdown and ~70 KB of JSON. There is no network hop.

## 7. Extension points

- **New market** — add a `MarketProfile` and keyword sets per category; add the enum value in `schemas.Market`; the legal agent picks it up automatically.
- **New scene** — add a `Category` to `cultural_points.CATEGORIES`; classification is weighted keyword scoring, so no retraining.
- **LLM adapter** — implement `Agent.run()` against `prompts/*.md`; keep the output Pydantic model identical so the renderer and API do not change.
- **New export** — read `AnalysisReport`; the schema is the contract.
