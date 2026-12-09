# Contributing

Thanks for taking a look. This project is deliberately small: a deterministic
pipeline, a typed contract and a dashboard. Keep changes in that spirit.

## Setup

```bash
git clone https://github.com/onesummer999/local-to-global-previs.git
cd local-to-global-previs
python -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
pytest -q
uvicorn src.main:app --host 127.0.0.1 --port 8787 --reload
```

## Ground rules

1. **Text only.** No video rendering, no image generation, no paid API calls. The
   project's value is that it runs offline for $0.
2. **Deterministic.** No `random`, no wall-clock branching, no network in agents.
   All variation goes through `stable_seed()`.
3. **Typed.** A new field means a new Pydantic field with a description; the
   schema is a public contract (`/api/schema/report`).
4. **Evidence over assertion.** Security and legal claims must be derivable from
   `security_evidence` or a market profile — never hard-coded "pass".
5. **No real data.** Never commit a photo of a person, a `.env`, a session folder
   or anything under `data/`.

## Where things live

| You want to… | Edit |
| --- | --- |
| add a Korean scene | `src/knowledge/cultural_points.py` (`CATEGORIES`, `ANCHOR_KO`) |
| add a hook structure | `src/knowledge/viral_patterns.py` + `HOOK_SCRIPTS` in `src/agents/discovery.py` |
| add a market | `src/knowledge/markets.py`, `Market` enum in `src/schemas.py` |
| change cut grammar | `src/agents/video.py` |
| change wording/tone | `src/agents/writer.py`, `src/agents/discovery.py` |
| change token/revenue logic | `src/agents/finance.py` |
| change the legal checklist | `src/agents/legal_security.py` |
| change the UI | `templates/index.html`, `static/css/dashboard.css`, `static/js/dashboard.js` |
| regenerate images | `python scripts/make_sample_photo.py && python scripts/make_assets.py` |

## Style

- Python 3.12, type hints on public functions, no `print` in `src/`.
- Korean UI strings stay Korean; report content stays English (it is the
  deliverable for PH/TW/EU distribution), with a Korean one-line summary per agent.
- Never render user or agent text with `innerHTML`; use `textContent`.
- Keep the CSP intact: no inline `<script>` or `on*` attributes.

## Tests

Every change should keep `pytest -q` green (51 tests today). Add a test when you:

- add a validation rule (upload, memo, session),
- change cut/runtime maths (assert the sum still equals the runtime),
- add a legal status branch,
- add an endpoint.

## Pull requests

- One topic per PR, with a short "what / why / how verified" description.
- Include the output of `pytest -q`.
- If you change `README.md`, mirror the section in `README_KR.md`.
- Screenshots are welcome for UI changes; regenerate `docs/images/dashboard.png`
  with `scripts/make_assets.py` rather than pasting a raw capture.

## Reporting a problem

Open an issue with: input type (photo size / memo length), the error code from
the JSON envelope, and the relevant section of the report. Do not attach a
personal photo — reproduce with `docs/images/sample-input.jpg`.

## License

By contributing you agree your work is released under the MIT License.
