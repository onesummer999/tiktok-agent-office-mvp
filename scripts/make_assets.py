"""Generate the three repository images with Pillow (offline, no browser).

    python scripts/make_assets.py

Outputs
-------
docs/images/architecture.png    1600x900  pipeline diagram
docs/images/social-preview.png  1280x640  GitHub social preview (exact size)
docs/images/dashboard.png       1440x980  faithful render of the dashboard UI

The dashboard image is drawn from the same palette, layout and copy as
``templates/index.html`` + ``static/css/dashboard.css``, using a real report
produced by the pipeline, so it matches what runs at 127.0.0.1:8787.
"""

from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.config import get_settings  # noqa: E402
from src.digests import stage_digest  # noqa: E402
from src.leads import LEADS  # noqa: E402
from src.pipeline import Pipeline  # noqa: E402
from src.schemas import Market, PhotoSignals, Purpose  # noqa: E402
from src.utils.imaging import analyze_photo  # noqa: E402
from src.utils.security import validate_upload  # noqa: E402

OUT_DIR = ROOT / "docs" / "images"

FONT_PATH = "/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.otf"
MONO_CANDIDATES = (
    "/usr/share/fonts/pickle-hwp/NotoSansMonoCJKkr-Regular.otf",
    "/usr/share/fonts/truetype/liberation/LiberationMono-Regular.ttf",
)
MONO_PATH = next((p for p in MONO_CANDIDATES if Path(p).exists()), FONT_PATH)

BG = (10, 12, 17)
PANEL = (17, 20, 28)
PANEL_2 = (22, 26, 36)
PANEL_3 = (27, 32, 44)
LINE = (38, 44, 58)
TEXT = (233, 238, 247)
TEXT_2 = (194, 202, 216)
MUTED = (138, 148, 167)
ACCENT = (123, 241, 192)
ACCENT_DIM = (47, 107, 87)
BLUE = (142, 166, 255)
WARN = (255, 207, 112)
DANGER = (255, 122, 122)
WHITE = (255, 255, 255)


# --------------------------------------------------------------------------- #
# primitives
# --------------------------------------------------------------------------- #
def font(size: int, mono: bool = False) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(MONO_PATH if mono else FONT_PATH, size)


def text(draw, xy, value, size=14, color=TEXT, bold=False, mono=False, anchor="la"):
    f = font(size, mono)
    draw.text(
        xy,
        value,
        font=f,
        fill=color,
        anchor=anchor,
        stroke_width=1 if bold else 0,
        stroke_fill=color,
    )
    return draw.textlength(value, font=f)


def wrap(draw, value: str, size: int, max_width: float, mono: bool = False) -> list[str]:
    f = font(size, mono)
    words = value.split(" ")
    lines: list[str] = []
    current = ""
    for word in words:
        candidate = (current + " " + word).strip()
        if draw.textlength(candidate, font=f) <= max_width or not current:
            current = candidate
        else:
            lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


def paragraph(draw, xy, value, size=13, color=TEXT_2, max_width=300, leading=1.5, mono=False, bold=False):
    x, y = xy
    for line in wrap(draw, value, size, max_width, mono):
        text(draw, (x, y), line, size, color, bold=bold, mono=mono)
        y += int(size * leading)
    return y


def rounded(draw, box, radius=12, fill=PANEL, outline=None, width=1):
    draw.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=width)


def arrow(draw, start, end, color=ACCENT_DIM, width=2, head=7):
    draw.line([start, end], fill=color, width=width)
    x1, y1 = start
    x2, y2 = end
    if x2 >= x1:
        points = [(x2, y2), (x2 - head, y2 - head // 2), (x2 - head, y2 + head // 2)]
    else:
        points = [(x2, y2), (x2 + head, y2 - head // 2), (x2 + head, y2 + head // 2)]
    draw.polygon(points, fill=color)


def background(width: int, height: int, glow=(0.72, -0.05)) -> Image.Image:
    base = Image.new("RGB", (width, height), BG)
    overlay = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    # vertical lift
    for y in range(height):
        alpha = int(18 * (y / height))
        od.line([(0, y), (width, y)], fill=(16, 21, 34, alpha))
    # radial glows
    for cx, cy, radius, color in (
        (int(width * glow[0]), int(height * glow[1]), int(width * 0.55), (123, 241, 192, 26)),
        (int(width * 0.05), int(height * 1.05), int(width * 0.45), (142, 166, 255, 20)),
    ):
        for step in range(radius, 0, -12):
            a = int(color[3] * (1 - step / radius) ** 2)
            od.ellipse([cx - step, cy - step, cx + step, cy + step], fill=(color[0], color[1], color[2], a))
    base = Image.alpha_composite(base.convert("RGBA"), overlay)
    return base.convert("RGB")


def grid(img: Image.Image, step=40, color=(255, 255, 255, 7)) -> Image.Image:
    overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(overlay)
    w, h = img.size
    for x in range(0, w, step):
        d.line([(x, 0), (x, h)], fill=color, width=1)
    for y in range(0, h, step):
        d.line([(0, y), (w, y)], fill=color, width=1)
    return Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")


def pill(draw, xy, label, color=ACCENT, size=11, pad=(9, 4), mono=True):
    f = font(size, mono)
    w = draw.textlength(label, font=f) + pad[0] * 2
    h = size + pad[1] * 2 + 3
    x, y = xy
    rounded(draw, (x, y, x + w, y + h), radius=h // 2, fill=(color[0] // 10, color[1] // 10, color[2] // 10), outline=color)
    text(draw, (x + pad[0], y + pad[1]), label, size, color, mono=mono)
    return w


# --------------------------------------------------------------------------- #
# report for realistic copy
# --------------------------------------------------------------------------- #
def sample_report():
    settings = get_settings()
    photo_path = OUT_DIR / "sample-input.jpg"
    validated = validate_upload("sample.jpg", "image/jpeg", photo_path.read_bytes(), settings)
    metrics = analyze_photo(validated.image)
    signals = PhotoSignals(
        **metrics,
        source_format=validated.source_format,
        exif_present=True,
        gps_stripped=True,
        bytes_in=validated.bytes_in,
        sha256_12=validated.sha256_12,
    )
    result = Pipeline(settings, cache_size=0).run(
        photo=signals,
        memo="퇴근하고 편의점에서 컵라면 끓여 먹는 중. 옆자리 공시생이 삼각김밥 먹고 있음.",
        markets=[Market.PH, Market.TW, Market.EU],
        purpose=Purpose.PERSONAL,
        security_evidence={},
        masked_entities=[],
    )
    return result


def sample_digests(result) -> dict:
    """The same card digests the live desk shows, from this real report."""
    digests = {}
    for run in result.report.meta.runs:
        output = getattr(result.report, run.agent)
        digest = stage_digest(run.agent, output)
        digest["ms"] = run.duration_ms
        digests[run.agent] = digest
    return digests


# --------------------------------------------------------------------------- #
# 1. architecture
# --------------------------------------------------------------------------- #
def architecture(report) -> Image.Image:
    width, height = 1600, 900
    img = background(width, height)
    img = grid(img, 40)
    draw = ImageDraw.Draw(img)

    text(draw, (56, 40), "LOCAL → GLOBAL PREVIS", 34, TEXT, bold=True)
    text(draw, (58, 84), "one photo + one memo → five sequential agents → shootable previs, webtoon, money and law", 14, MUTED)
    text(draw, (1444, 46), "v1.0 · MIT", 12, MUTED, mono=True, anchor="ra")
    text(draw, (1444, 66), "no rendering · no paid API", 12, ACCENT, mono=True, anchor="ra")

    # input card
    rounded(draw, (56, 120, 316, 470), 16, PANEL, LINE)
    text(draw, (78, 142), "INPUT", 11, MUTED, mono=True)
    rounded(draw, (78, 168, 294, 268), 10, PANEL_2, LINE)
    text(draw, (94, 186), "photo", 12, ACCENT, mono=True)
    text(draw, (94, 208), "jpg · png · webp", 12, TEXT_2)
    text(draw, (94, 228), "≤ 8 MB · EXIF stripped", 11, MUTED, mono=True)
    text(draw, (94, 246), "palette · light · edges", 11, MUTED, mono=True)

    rounded(draw, (78, 286, 294, 396), 10, PANEL_2, LINE)
    text(draw, (94, 302), "situation memo", 12, BLUE, mono=True)
    memo = "퇴근하고 편의점에서\n컵라면 끓여 먹는 중.\n옆자리 공시생이\n삼각김밥 먹고 있음."
    y = 324
    for line in memo.split("\n"):
        text(draw, (94, y), line, 12, TEXT_2)
        y += 18

    text(draw, (78, 414), "→ ontology, not keywords", 11, MUTED)
    text(draw, (78, 434), "PII masked before any agent", 11, MUTED)

    arrow(draw, (316, 295), (360, 295))

    # agents
    agents = [
        ("01", "Discovery", "0.3s ontology analyst", "scene ontology · hook timeline · PH/TW/EU keywords", ACCENT),
        ("02", "Video", "10-year TikTok director", "runtime decision · cut-by-cut camera sheet", BLUE),
        ("03", "Writer", "30-year global storyteller", "4-cut webtoon · timecoded short-form script", ACCENT),
        ("04", "Finance", "revenue & token strategist", "hook/wow · OSMU · monetisation · token plan", BLUE),
        ("05", "Legal-Security", "compliance & security auditor", "security evidence · PH/TW/EU legal gate", ACCENT),
    ]
    top = 120
    card_h = 74
    gap = 7
    for index, (num, name, persona, output, color) in enumerate(agents):
        y0 = top + index * (card_h + gap)
        rounded(draw, (360, y0, 960, y0 + card_h), 13, PANEL, LINE)
        rounded(draw, (376, y0 + 14, 424, y0 + 60), 11, PANEL_3, color)
        text(draw, (400, y0 + 37), num, 18, color, bold=True, mono=True, anchor="mm")
        text(draw, (444, y0 + 10), name, 16, TEXT, bold=True)
        text(draw, (444, y0 + 32), persona, 10, MUTED, mono=True)
        text(draw, (444, y0 + 50), output, 11, TEXT_2)
        if index < len(agents) - 1:
            arrow(draw, (660, y0 + card_h), (660, y0 + card_h + gap - 2), color=ACCENT_DIM, width=2, head=5)

    arrow(draw, (960, 295), (1004, 295))

    # outputs
    rounded(draw, (1004, 120, 1544, 470), 16, PANEL, LINE)
    text(draw, (1026, 142), "OUTPUT", 11, MUTED, mono=True)
    outputs = [
        ("9:16 CONTI", f"{report.video.total_runtime_sec:g}s · {len(report.video.cuts)} cuts · {report.video.beat_sync_bpm} BPM", "camera moves · rhythm · audio"),
        ("4-CUT WEBTOON", "panels · dialogue · narration", "localised lines: PH · TW · EU"),
        ("MONEY + LAW", "OSMU · token ledger", "security · legal gate · disclosure"),
    ]
    y0 = 168
    for title, line1, line2 in outputs:
        rounded(draw, (1026, y0, 1522, y0 + 88), 12, PANEL_2, LINE)
        text(draw, (1044, y0 + 14), title, 12, ACCENT, bold=True, mono=True)
        text(draw, (1044, y0 + 38), line1, 13, TEXT)
        text(draw, (1044, y0 + 60), line2, 11, MUTED, mono=True)
        y0 += 100

    # infrastructure strip
    rounded(draw, (56, 540, 1544, 682), 16, PANEL, LINE)
    text(draw, (78, 558), "FASTAPI SURFACE", 11, MUTED, mono=True)
    text(draw, (78, 582), "127.0.0.1:8787  ·  POST /api/analyze  ·  GET /api/report/{id}  ·  GET /api/report/{id}/markdown", 12, TEXT_2, mono=True)
    chips = [
        "per-session 0700 folder",
        "TTL auto-cleanup",
        "magic-byte upload check",
        "EXIF/GPS strip",
        "PII mask",
        "CSP + textContent",
    ]
    x = 78
    for chip in chips:
        x += pill(draw, (x, 612), chip, ACCENT, 10) + 10
    text(draw, (78, 652), "stateless JSON in / Markdown out  →  n8n HTTP node · MCP tool · Chrome extension", 11, MUTED)

    # bottom row
    rounded(draw, (56, 704, 768, 856), 14, PANEL, LINE)
    text(draw, (78, 722), "WHY IT TRAVELS", 11, MUTED, mono=True)
    paragraph(draw, (78, 748), report.discovery.ontology.cultural_point, 12, TEXT_2, max_width=660, leading=1.55)

    rounded(draw, (788, 704, 1544, 856), 14, PANEL, LINE)
    text(draw, (810, 722), "SAMPLE RUN", 11, MUTED, mono=True)
    rows = [
        ("scene", report.discovery.scene_category_ko + " / " + report.discovery.scene_category),
        ("core object", report.discovery.ontology.core_object),
        ("hook window", f"{report.discovery.hook_window_sec:g}s → {report.discovery.narrative_load} load"),
        ("runtime", f"{report.video.total_runtime_sec:g}s · {len(report.video.cuts)} cuts"),
        ("cost", "$0.00 · offline deterministic engine"),
    ]
    y = 748
    for key, value in rows:
        text(draw, (810, y), key, 10, MUTED, mono=True)
        text(draw, (930, y), value, 12, TEXT_2)
        y += 20

    return img


# --------------------------------------------------------------------------- #
# 2. social preview 1280x640
# --------------------------------------------------------------------------- #
def social_preview() -> Image.Image:
    width, height = 1280, 640
    img = background(width, height, glow=(0.86, 0.02))
    draw = ImageDraw.Draw(img)

    # phone mock
    px, py, pw, ph = 858, 56, 320, 528
    rounded(draw, (px, py, px + pw, py + ph), 30, (16, 20, 28), (48, 56, 72), width=2)
    rounded(draw, (px + 10, py + 10, px + pw - 10, py + ph - 10), 24, (10, 12, 17), LINE)
    draw.rounded_rectangle((px + 138, py + 22, px + 182, py + 28), radius=3, fill=LINE)
    text(draw, (px + 24, py + 40), "PREVIS · 24s", 10, ACCENT, mono=True)

    colors = [(58, 42, 34), (44, 52, 62), (62, 48, 36), (38, 46, 40)]
    panel_top = py + 66
    for i in range(4):
        y0 = panel_top + i * 66
        rounded(draw, (px + 24, y0, px + pw - 24, y0 + 58), 8, colors[i], (72, 82, 100))
        text(draw, (px + 34, y0 + 8), f"CUT {i + 1}", 9, ACCENT, mono=True, bold=True)
        draw.line([(px + 34, y0 + 30), (px + pw - 42, y0 + 30)], fill=(96, 104, 120), width=3)
        draw.line([(px + 34, y0 + 40), (px + pw - 70, y0 + 40)], fill=(82, 90, 106), width=3)

    for i in range(4):
        draw.line([(px + 26, py + 338 + i * 13), (px + pw - 30 - (i % 2) * 34, py + 338 + i * 13)], fill=(54, 62, 78), width=5)
    rounded(draw, (px + 24, py + 394, px + pw - 24, py + 432), 8, (22, 40, 34), ACCENT_DIM)
    text(draw, (px + 40, py + 408), "4-cut webtoon · conti · gate", 10, ACCENT, mono=True)
    for i, (label, color) in enumerate((("01 Discovery", ACCENT), ("02 Video", BLUE), ("03 Writer", ACCENT))):
        y0 = py + 440 + i * 26
        rounded(draw, (px + 24, y0, px + pw - 24, y0 + 22), 6, PANEL_2, LINE)
        draw.ellipse([px + 34, y0 + 7, px + 42, y0 + 15], fill=color)
        text(draw, (px + 50, y0 + 4), label, 9, TEXT_2, mono=True)

    # left copy
    text(draw, (72, 92), "LOCAL  →  GLOBAL", 15, ACCENT, mono=True)
    text(draw, (70, 120), "Previs", 78, TEXT, bold=True)
    text(draw, (70, 206), "from one photo", 78, TEXT, bold=True)
    text(draw, (70, 292), "and one memo.", 78, MUTED, bold=True)

    text(draw, (74, 396), "Five sequential agents turn a Korean daily-life photo into a", 19, TEXT_2)
    text(draw, (74, 424), "shootable 9:16 conti, a 4-cut webtoon, and a", 19, TEXT_2)
    text(draw, (74, 452), "monetisation + compliance report. Text only.", 19, TEXT_2)

    badges = [
        ("Python 3.12+", ACCENT, 100),
        ("FastAPI", ACCENT, 68),
        ("Multi-Agent", BLUE, 92),
        ("No-Render / Low-Token", BLUE, 140),
        ("MIT", MUTED, 46),
    ]
    x = 72
    for label, color, box_w in badges:
        rounded(draw, (x, 498, x + box_w, 524), 13, (color[0] // 9, color[1] // 9, color[2] // 9), color)
        text(draw, (x + 10, 504), label, 10, color, mono=True)
        x += box_w + 10

    text(draw, (74, 566), "github.com/onesummer999/local-to-global-previs", 15, MUTED, mono=True)
    text(draw, (74, 594), "no Sora · no OpenAI bill · deterministic, offline, 5 personas", 12, MUTED)

    return img


# --------------------------------------------------------------------------- #
# 3. dashboard capture
# --------------------------------------------------------------------------- #
PAPER = (247, 242, 231)
PAPER_LINE = (221, 211, 189)
INK = (34, 36, 42)
INK_2 = (77, 81, 92)
INK_3 = (124, 128, 138)
GOLD = (139, 122, 82)


def _cover(image: Image.Image, width: int, height: int, anchor: float = 0.12) -> Image.Image:
    ratio = max(width / image.width, height / image.height)
    resized = image.resize((round(image.width * ratio), round(image.height * ratio)), Image.LANCZOS)
    left = (resized.width - width) // 2
    top = max(0, min(resized.height - height, round((resized.height - height) * anchor)))
    return resized.crop((left, top, left + width, top + height))


def _paste_rounded(canvas: Image.Image, image: Image.Image, box, radius: int) -> None:
    width = box[2] - box[0]
    height = box[3] - box[1]
    mask = Image.new("L", (width, height), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, width - 1, height - 1], radius=radius, fill=255)
    canvas.paste(image, (box[0], box[1]), mask)


def _dashed(draw, start, end, color=PAPER_LINE, dash=4, gap=3) -> None:
    x = start[0]
    while x < end[0]:
        draw.line([(x, start[1]), (min(x + dash, end[0]), start[1])], fill=color)
        x += dash + gap


def _chip(draw, xy, label, color=MUTED, size=9, anchor_right=False):
    f = font(size, True)
    width = draw.textlength(label, font=f) + 18
    height = size + 12
    x, y = xy
    if anchor_right:
        x -= width
    rounded(draw, (x, y, x + width, y + height), radius=height // 2, fill=None, outline=color)
    text(draw, (x + 9, y + 5), label, size, color, mono=True)
    return width


def dashboard(report, digests: dict) -> Image.Image:
    width, height = 1440, 1520
    img = background(width, height, glow=(0.86, -0.02))
    draw = ImageDraw.Draw(img)
    leads = list(LEADS)

    # -- topbar ------------------------------------------------------------
    draw.rectangle([0, 0, width, 64], fill=(12, 14, 20))
    draw.line([(0, 64), (width, 64)], fill=(30, 36, 48))
    rounded(draw, (40, 13, 78, 51), 11, (30, 60, 50), ACCENT_DIM)
    text(draw, (59, 32), "P", 18, ACCENT, bold=True, anchor="mm")
    text(draw, (92, 15), "PREVIS OPS DESK", 13, TEXT, bold=True)
    text(draw, (92, 35), "LOCAL → GLOBAL · 팀장 5명 라이브 데스크", 10.5, MUTED)

    x = width - 40
    x -= _chip(draw, (x, 24), "v1.0.0", MUTED, 9, True) + 8
    x -= _chip(draw, (x, 24), "$0 / run", MUTED, 9, True) + 8
    x -= _chip(draw, (x, 24), "오프라인 · 외부 호출 없음", MUTED, 9, True) + 8
    x -= _chip(draw, (x, 24), "엔진 rule-based", ACCENT, 9, True) + 8
    x -= _chip(draw, (x, 24), "● LIVE", ACCENT, 9, True) + 8

    # -- hero --------------------------------------------------------------
    text(draw, (40, 86), "TEAM LEAD DESK · 5 PERSONAS", 9, ACCENT, mono=True)
    text(draw, (40, 104), "퇴근길 사진 한 장을,", 33, TEXT, bold=True)
    name_width = text(draw, (40, 148), "다섯 명이", 33, ACCENT, bold=True)
    text(draw, (40 + name_width, 148), " 일해서 콘티로", 33, TEXT, bold=True)
    paragraph(
        draw,
        (40, 202),
        "사진과 상황 메모를 넘기면 다섯 팀장이 순서대로 일합니다. 지금 누가 붙잡고 있는지, "
        "끝난 팀장이 무엇을 내놓았는지 카드와 로그에 바로 남습니다.",
        12.5,
        TEXT_2,
        max_width=760,
        leading=1.6,
    )

    facts = [
        ("파이프라인", "순차 5단계 · 실측 시간"),
        ("엔진", "rule-based · 오프라인"),
        ("비용", "$0 · 토큰 과금 없음"),
        ("보관", "30분 뒤 자동 삭제"),
    ]
    fx = 40
    for key, value in facts:
        box_w = draw.textlength(value, font=font(11)) + 26
        rounded(draw, (fx, 256, fx + box_w, 298), 10, (18, 21, 29), LINE)
        text(draw, (fx + 12, 262), key, 8, MUTED, mono=True)
        text(draw, (fx + 12, 276), value, 11, TEXT_2)
        fx += box_w + 8

    # orbit
    cx, cy = 1238, 196
    for radius, color, dashed in ((104, (123, 241, 192, 40), False), (76, (142, 166, 255, 40), False), (48, (255, 255, 255, 22), True)):
        if dashed:
            for step in range(0, 360, 12):
                draw.arc([cx - radius, cy - radius, cx + radius, cy + radius], step, step + 5, fill=color, width=1)
        else:
            draw.ellipse([cx - radius, cy - radius, cx + radius, cy + radius], outline=color, width=1)
    draw.ellipse([cx - 34, cy - 34, cx + 34, cy + 34], fill=(18, 26, 30), outline=ACCENT_DIM)
    text(draw, (cx, cy - 10), "5", 24, ACCENT, bold=True, mono=True, anchor="mm")
    text(draw, (cx, cy + 14), "LEADS", 7, MUTED, mono=True, anchor="mm")

    import math

    for index in range(5):
        angle = math.radians(-90 + index * 72)
        px = cx + math.cos(angle) * 104
        py = cy + math.sin(angle) * 104
        if index <= 1:
            color = ACCENT
        elif index == 2:
            color = WARN
        else:
            color = (74, 85, 102)
        draw.ellipse([px - 4.5, py - 4.5, px + 4.5, py + 4.5], fill=color)
        if index <= 2:
            draw.ellipse([px - 8, py - 8, px + 8, py + 8], outline=color, width=1)

    # -- board -------------------------------------------------------------
    text(draw, (40, 330), "팀장 보드", 15, TEXT, bold=True)
    text(
        draw,
        (40, 353),
        "카드를 누르면 그 팀장에게 명령이 갑니다. 파이프라인은 순차 의존이라 선택과 상관없이 다섯 명이 모두 실행됩니다.",
        10,
        MUTED,
    )
    text(draw, (1400, 334), "● 대기     ● 작업 중     ● 완료", 9, MUTED, mono=True, anchor="ra")

    card_top = 380
    card_h = 342
    card_w = 262
    gap = 12
    running_index = 2

    for index, lead in enumerate(leads):
        x0 = 40 + index * (card_w + gap)
        x1 = x0 + card_w
        y0, y1 = card_top, card_top + card_h

        draw.rounded_rectangle([x0 + 2, y0 + 6, x1 + 2, y1 + 8], radius=14, fill=(5, 6, 9))
        rounded(draw, (x0, y0, x1, y1), 14, PAPER, (0, 0, 0))

        photo = _cover(Image.open(ROOT / "static" / "img" / "leads" / lead.image).convert("RGB"), card_w, 158)
        _paste_rounded(img, photo, (x0, y0, x1, y0 + 158), 14)

        # paper fade at the foot of the portrait
        fade = Image.new("RGBA", (card_w, 54), (0, 0, 0, 0))
        fd = ImageDraw.Draw(fade)
        for row in range(54):
            alpha = int(255 * (row / 54) ** 1.6)
            fd.line([(0, row), (card_w, row)], fill=PAPER + (alpha,))
        img.paste(fade, (x0, y0 + 104), fade)

        text(draw, (x0 + 12, y0 + 10), "0" + str(index + 1), 9, INK_3, mono=True)

        done = index < running_index
        running = index == running_index
        if running:
            band = Image.new("RGBA", (card_w, 158), (255, 207, 112, 0))
            bd = ImageDraw.Draw(band)
            for row in range(158):
                distance = abs(row - 96) / 158
                bd.line([(0, row), (card_w, row)], fill=(255, 207, 112, int(90 * max(0, 1 - distance * 1.6))))
            img.paste(band, (x0, y0), band)
            draw.line([(x0, y0 + 96), (x1, y0 + 96)], fill=(255, 224, 150), width=2)

        state = "완료" if done else ("작업 중" if running else "대기")
        pill_w = draw.textlength(state, font=font(8.5, True)) + 22
        pill_fill = (227, 246, 236) if done else ((255, 244, 216) if running else (255, 255, 252))
        pill_line = (182, 220, 199) if done else ((233, 207, 149) if running else PAPER_LINE)
        pill_ink = (20, 106, 75) if done else ((122, 90, 16) if running else INK_2)
        rounded(draw, (x1 - 10 - pill_w, y0 + 10, x1 - 10, y0 + 30), 10, pill_fill, pill_line)
        dot_color = (23, 151, 106) if done else ((217, 155, 22) if running else (168, 163, 150))
        draw.ellipse([x1 - 10 - pill_w + 8, y0 + 17, x1 - 10 - pill_w + 14, y0 + 23], fill=dot_color)
        text(draw, (x1 - 10 - pill_w + 17, y0 + 13), state, 8.5, pill_ink, mono=True)

        text(draw, (x0 + 12, y0 + 150), lead.role.upper(), 8, GOLD, mono=True)
        text(draw, (x0 + 12, y0 + 164), lead.name, 16, INK, bold=True)
        text(draw, (x0 + 12, y0 + 188), lead.title, 9.5, INK_3)

        draw.line([(x0 + 12, y0 + 212), (x1 - 12, y0 + 212)], fill=PAPER_LINE)
        digest = digests.get(lead.agent_id)
        metric = digest["metric"] if digest and done else None
        value_text = str(metric["value"]) if metric else "—"
        text(draw, (x0 + 12, y0 + 222), value_text, 23, INK if not running else (176, 119, 8), bold=True, mono=True)
        unit_w = draw.textlength(value_text, font=font(23, True))
        text(draw, (x0 + 16 + unit_w, y0 + 232), lead.metric_unit, 9.5, INK_2)
        text(draw, (x1 - 12, y0 + 226), lead.metric_label, 8, INK_3, mono=True, anchor="ra")

        filled = min(10, int(metric["value"])) if metric else 0
        tick_w = (card_w - 24 - 9 * 3) / 10
        for tick in range(10):
            tx = x0 + 12 + tick * (tick_w + 3)
            color = (38, 48, 44) if tick < filled else (220, 210, 189)
            if running and tick == 0:
                color = (220, 210, 189)
            draw.rounded_rectangle([tx, y0 + 258, tx + tick_w, y0 + 261], radius=1.5, fill=color)

        summary = digest["summary"] if digest and done else ("실행 대기" if not running else "지금 이 팀장이 붙잡고 있습니다")
        lines = wrap(draw, summary, 9.5, card_w - 24)
        for row, line in enumerate(lines[:2]):
            text(draw, (x0 + 12, y0 + 272 + row * 14), line, 9.5, INK_2)

        draw.line([(x0, y1 - 30), (x1, y1 - 30)], fill=PAPER_LINE)
        action = "결과 보기" if done else "선택"
        text(draw, (x0 + 12, y1 - 21), action, 8.5, GOLD if not done else (20, 106, 75), mono=True)
        ms_text = (str(digests[lead.agent_id]["ms"]) + "ms") if digest and done else ""
        text(draw, (x1 - 12, y1 - 21), ms_text, 8.5, INK_3, mono=True, anchor="ra")

    # -- command panel -----------------------------------------------------
    panel_top = 748
    panel_bottom = 1330
    left_x0, left_x1 = 40, 412
    rounded(draw, (left_x0, panel_top, left_x1, panel_bottom), 16, (17, 20, 28), LINE)
    text(draw, (left_x0 + 20, panel_top + 18), "명령 패널", 15, TEXT, bold=True)
    text(draw, (left_x0 + 20, panel_top + 40), "사진 · 메모 · 시장을 넘기면 팀장들이 순서대로 붙습니다.", 9.5, MUTED)

    text(draw, (left_x0 + 20, panel_top + 62), "01 · 사진", 8.5, MUTED, mono=True)
    photo = _cover(Image.open(OUT_DIR / "sample-input.jpg").convert("RGB"), left_x1 - left_x0 - 40, 112, anchor=0.62)
    _paste_rounded(img, photo, (left_x0 + 20, panel_top + 78, left_x1 - 20, panel_top + 190), 11)
    rounded(draw, (left_x0 + 20, panel_top + 78, left_x1 - 20, panel_top + 190), 11, None, (58, 70, 90))

    text(draw, (left_x0 + 20, panel_top + 204), "02 · 상황 메모", 8.5, MUTED, mono=True)
    rounded(draw, (left_x0 + 20, panel_top + 220, left_x1 - 20, panel_top + 282), 10, (22, 26, 36), LINE)
    for row, line in enumerate(("퇴근하고 편의점에서 컵라면 끓여 먹는 중.", "옆자리 공시생이 삼각김밥 먹고 있음.")):
        text(draw, (left_x0 + 32, panel_top + 230 + row * 17), line, 10, TEXT_2)
    text(draw, (left_x1 - 34, panel_top + 264), "44/600", 8, MUTED, mono=True, anchor="ra")

    text(draw, (left_x0 + 20, panel_top + 296), "03 · 타깃 시장", 8.5, MUTED, mono=True)
    for index, (code, label) in enumerate((("PH", "Philippines"), ("TW", "Taiwan"), ("EU", "Europe"))):
        bx = left_x0 + 20 + index * 118
        rounded(draw, (bx, panel_top + 312, bx + 110, panel_top + 350), 10, (26, 48, 42), ACCENT_DIM)
        text(draw, (bx + 11, panel_top + 317), code, 11, ACCENT, bold=True, mono=True)
        text(draw, (bx + 11, panel_top + 332), label, 8, TEXT_2)

    text(draw, (left_x0 + 20, panel_top + 362), "04 · 용도", 8.5, MUTED, mono=True)
    rounded(draw, (left_x0 + 20, panel_top + 378, left_x1 - 20, panel_top + 412), 10, (22, 26, 36), LINE)
    text(draw, (left_x0 + 32, panel_top + 388), "개인 기록 / 포트폴리오", 10, TEXT_2)
    text(draw, (left_x1 - 34, panel_top + 388), "▾", 9, MUTED, anchor="ra")

    rounded(draw, (left_x0 + 20, panel_top + 424, left_x1 - 20, panel_top + 460), 10, (16, 30, 26), ACCENT_DIM)
    text(draw, (left_x0 + 34, panel_top + 432), "▸ 선택 없음 · 다섯 팀장 전원에게 전달합니다.", 9, TEXT_2)
    rounded(draw, (left_x0 + 20, panel_top + 470, left_x1 - 20, panel_top + 508), 11, (88, 214, 176))
    text(draw, ((left_x0 + left_x1) / 2, panel_top + 489), "다섯 팀장에게 전달", 12.5, (4, 18, 12), bold=True, anchor="mm")

    paragraph(
        draw,
        (left_x0 + 20, panel_top + 520),
        "사진은 EXIF를 제거해 다시 인코딩하고, 세션 폴더는 30분 뒤 자동 삭제됩니다. 외부 API로 전송되지 않습니다.",
        8.5,
        MUTED,
        max_width=left_x1 - left_x0 - 40,
        leading=1.6,
    )

    # -- live panel --------------------------------------------------------
    live_x0, live_x1 = 424, 1400
    rounded(draw, (live_x0, panel_top, live_x1, panel_bottom), 16, (17, 20, 28), LINE)
    text(draw, (live_x0 + 20, panel_top + 18), "라이브 진행", 15, TEXT, bold=True)
    text(draw, (live_x0 + 20, panel_top + 40), "끝난 팀장부터 카드에 결과가 쌓입니다. 지연 없이 실제 실행 순서 그대로.", 9.5, MUTED)
    text(draw, (live_x1 - 96, panel_top + 18), "ZONE", 8, MUTED, mono=True)
    text(draw, (live_x1 - 96, panel_top + 30), "2", 22, ACCENT, bold=True, mono=True)
    text(draw, (live_x1 - 82, panel_top + 38), "/5", 10, MUTED, mono=True)

    bar_y = panel_top + 66
    rounded(draw, (live_x0 + 20, bar_y, live_x1 - 20, bar_y + 6), 3, (27, 32, 43), (30, 36, 48))
    fill_w = int((live_x1 - 20 - (live_x0 + 20)) * 0.4)
    draw.rounded_rectangle([live_x0 + 20, bar_y, live_x0 + 20 + fill_w, bar_y + 6], radius=3, fill=ACCENT)
    text(draw, (live_x0 + 20, bar_y + 12), "3단계 · 엘레노어 보스 라이터 팀장 작업 중", 8.5, MUTED, mono=True)
    text(draw, (live_x1 - 20, bar_y + 12), "7.6s", 8.5, TEXT_2, mono=True, anchor="ra")

    stream_top = panel_top + 96
    stream_bottom = stream_top + 236
    rounded(draw, (live_x0 + 20, stream_top, live_x1 - 20, stream_bottom), 11, (11, 14, 20), LINE)
    draw.rectangle([live_x0 + 21, stream_top + 1, live_x1 - 21, stream_top + 27], fill=(20, 24, 32))
    text(draw, (live_x0 + 32, stream_top + 9), "STREAM", 8, ACCENT, mono=True)
    text(draw, (live_x1 - 32, stream_top + 9), "표시 페이싱 600ms/단계 · 각 줄의 ms는 실제 실행 시간", 8, MUTED, mono=True, anchor="ra")

    log_rows = [
        ("15:41:02.118", "system", "파이프라인 준비 · 5명 순차 실행 · 엔진 rule-based", MUTED),
        ("15:41:02.121", "discovery", "▸ 시작 · 0.3s Ontology Analyst", BLUE),
        ("15:41:02.724", "discovery", "완료 1ms · 오프닝 훅 비트 5비트 · '24시 편의점' 장면을 'Paradox Claim' 구조로 읽음.", ACCENT),
        ("15:41:02.726", "video", "▸ 시작 · 10-year TikTok Director", BLUE),
        ("15:41:03.328", "video", "완료 0ms · 연출 컷 8컷 · 총 24초·8컷·104BPM·9:16.", ACCENT),
        ("15:41:03.330", "writer", "▸ 시작 · 30-year Global Storyteller", BLUE),
        ("15:41:03.332", "writer", "실행 중 … 4컷 웹툰 + 숏폼 스크립트 작성", TEXT_2),
        ("15:41:03.334", "finance", "대기 · 재무 부장 (앞 단계 산출물을 입력으로 받습니다)", (85, 94, 108)),
        ("15:41:03.334", "legal_security", "대기 · 법률·보안 부장", (85, 94, 108)),
    ]
    row_y = stream_top + 36
    for stamp, agent, message, color in log_rows:
        text(draw, (live_x0 + 32, row_y), stamp, 8, (91, 102, 117), mono=True)
        text(draw, (live_x0 + 116, row_y), agent, 8, BLUE if agent != "discovery" else BLUE, mono=True)
        text(draw, (live_x0 + 216, row_y), message[:118], 8, color, mono=True)
        row_y += 18

    queue_top = stream_bottom + 18
    text(draw, (live_x0 + 20, queue_top), "실행 대기열", 11, TEXT, bold=True)
    text(draw, (live_x1 - 20, queue_top + 2), "앞 팀장의 산출물이 다음 팀장의 입력입니다", 8, MUTED, mono=True, anchor="ra")
    row_y = queue_top + 24
    for index, lead in enumerate(leads):
        state = "완료" if index < 2 else ("작업 중" if index == 2 else "대기")
        state_color = ACCENT if index < 2 else (WARN if index == 2 else MUTED)
        fill = (20, 30, 26) if index < 2 else ((33, 30, 20) if index == 2 else (22, 26, 36))
        outline = ACCENT_DIM if index < 2 else (LINE if index != 2 else (120, 100, 50))
        rounded(draw, (live_x0 + 20, row_y, live_x1 - 20, row_y + 30), 9, fill, outline)
        text(draw, (live_x0 + 32, row_y + 9), "0" + str(index + 1), 8.5, MUTED, mono=True)
        text(draw, (live_x0 + 62, row_y + 8), lead.name, 10, TEXT if index <= 2 else TEXT_2)
        text(draw, (live_x0 + 62 + draw.textlength(lead.name, font=font(10)) + 6, row_y + 10), lead.role, 8, MUTED)
        text(draw, (live_x1 - 118, row_y + 9), state, 8, state_color, mono=True)
        ms_text = f"{digests[lead.agent_id]['ms']}ms" if index < 2 else "—"
        text(draw, (live_x1 - 32, row_y + 9), ms_text, 8, MUTED, mono=True, anchor="ra")
        row_y += 35

    # -- result panel ------------------------------------------------------
    result_top = panel_bottom + 16
    result_bottom = result_top + 138
    rounded(draw, (40, result_top, 1400, result_bottom), 16, (17, 20, 28), LINE)
    text(draw, (720, result_top + 28), "아직 콘티가 없습니다", 18, TEXT, bold=True, anchor="mm")
    text(
        draw,
        (720, result_top + 56),
        "리포트 탭 · Markdown / JSON 다운로드 · 팀장 카드의 '작업 결과 보기'가 이 자리에 열립니다.",
        10,
        MUTED,
        anchor="mm",
    )
    tags = ["9:16 conti", "4-cut webtoon", "PH · TW · EU", "$0"]
    total_w = sum(draw.textlength(tag, font=font(8.5, True)) + 18 for tag in tags) + 6 * (len(tags) - 1)
    tx = 720 - total_w / 2
    for tag in tags:
        w = _chip(draw, (tx, result_top + 82), tag, MUTED, 8.5)
        tx += w + 6

    text(draw, (40, height - 26), "local-to-global-previs · MIT", 8.5, MUTED, mono=True)
    text(draw, (1400, height - 26), "No video rendering · text-only previs · deterministic 5-agent pipeline", 8.5, MUTED, mono=True, anchor="ra")

    return img


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    result = sample_report()
    report = result.report
    digests = sample_digests(result)

    arch = architecture(report)
    arch.save(OUT_DIR / "architecture.png", optimize=True)
    print("architecture.png", arch.size)

    social = social_preview()
    assert social.size == (1280, 640), social.size
    social.save(OUT_DIR / "social-preview.png", optimize=True)
    print("social-preview.png", social.size)

    dash = dashboard(report, digests)
    dash.save(OUT_DIR / "dashboard.png", optimize=True)
    print("dashboard.png", dash.size)


if __name__ == "__main__":
    main()
