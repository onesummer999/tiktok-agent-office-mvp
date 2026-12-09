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
    return result.report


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
def dashboard(report) -> Image.Image:
    width, height = 1440, 980
    img = background(width, height, glow=(0.8, 0.0))
    draw = ImageDraw.Draw(img)

    # topbar
    draw.rectangle([0, 0, width, 66], fill=(12, 14, 20))
    draw.line([(0, 66), (width, 66)], fill=(30, 36, 48))
    rounded(draw, (32, 14, 72, 54), 12, (30, 60, 50), ACCENT_DIM)
    text(draw, (52, 33), "P", 20, ACCENT, bold=True, anchor="mm")
    text(draw, (86, 18), "LOCAL → GLOBAL PREVIS", 13, TEXT, bold=True)
    text(draw, (86, 38), "사진 한 장 + 메모 한 줄 → 숏폼·웹툰 콘티", 11, MUTED)
    pill(draw, (1150, 22), "v1.0.0", ACCENT, 10)
    pill(draw, (1214, 22), "No render · No paid API", MUTED, 10)

    # left panel
    rounded(draw, (32, 88, 468, 944), 16, (17, 20, 28), LINE)
    text(draw, (56, 108), "새 프리비즈", 19, TEXT, bold=True)
    text(draw, (56, 136), "사진과 상황 메모를 넣으면 5개 에이전트가 순차로 돕니다.", 10, MUTED)

    text(draw, (56, 166), "01 · 사진", 10, MUTED, mono=True)
    photo = Image.open(OUT_DIR / "sample-input.jpg").convert("RGB")
    # cover-crop into 392x150
    target = (392, 168)
    ratio = max(target[0] / photo.width, target[1] / photo.height)
    resized = photo.resize((int(photo.width * ratio) + 1, int(photo.height * ratio) + 1), Image.LANCZOS)
    left = (resized.width - target[0]) // 2
    top_crop = max(0, min(resized.height - target[1], int(resized.height * 0.60) - target[1] // 2))
    cropped = resized.crop((left, top_crop, left + target[0], top_crop + target[1]))
    img.paste(cropped, (56, 186))
    rounded(draw, (56, 186, 448, 354), 12, None, (58, 70, 90))
    pill(draw, (330, 322), "다른 사진 선택", TEXT_2, 9)

    text(draw, (56, 372), "02 · 상황 메모", 10, MUTED, mono=True)
    rounded(draw, (56, 392, 448, 480), 10, (22, 26, 36), LINE)
    memo = "퇴근하고 편의점에서 컵라면 끓여 먹는 중.\n옆자리 공시생이 삼각김밥 먹고 있음."
    y = 406
    for line in memo.split("\n"):
        text(draw, (68, y), line, 12, TEXT_2)
        y += 21
    text(draw, (356, 458), "44/600", 9, MUTED, mono=True)

    text(draw, (56, 498), "03 · 타깃 시장", 10, MUTED, mono=True)
    for i, (code, label) in enumerate((("PH", "Philippines"), ("TW", "Taiwan"), ("EU", "Europe"))):
        x0 = 56 + i * 134
        rounded(draw, (x0, 518, x0 + 124, 562), 10, (28, 52, 45), ACCENT)
        text(draw, (x0 + 12, 524), code, 12, ACCENT, bold=True, mono=True)
        text(draw, (x0 + 12, 544), label, 9, TEXT_2)

    text(draw, (56, 580), "04 · 용도", 10, MUTED, mono=True)
    rounded(draw, (56, 600, 448, 638), 10, (22, 26, 36), LINE)
    text(draw, (68, 611), "개인 기록 / 포트폴리오", 12, TEXT_2)
    text(draw, (428, 611), "▾", 11, MUTED)

    # primary button (gradient-ish two-layer)
    rounded(draw, (56, 660, 448, 704), 12, (88, 214, 176))
    text(draw, (252, 682), "프리비즈 생성", 14, (4, 18, 12), bold=True, anchor="mm")

    paragraph(
        draw,
        (56, 718),
        "사진은 EXIF를 제거해 다시 인코딩하고, 세션 폴더는 30분 뒤 자동 삭제됩니다. 외부 API로 전송되지 않습니다.",
        9,
        MUTED,
        max_width=390,
        leading=1.6,
    )

    # stepper
    draw.line([(56, 772), (448, 772)], fill=(30, 36, 48))
    steps = [("Discovery", "2ms"), ("Director", "1ms"), ("Storyteller", "0ms"), ("Finance", "0ms"), ("Legal", "0ms")]
    y = 790
    for label, ms in steps:
        draw.ellipse([56, y + 3, 65, y + 12], fill=ACCENT)
        text(draw, (74, y), label, 11, TEXT_2)
        text(draw, (420, y), ms, 9, MUTED, mono=True, anchor="ra")
        y += 26

    text(draw, (56, 922), "agent 04 · finance", 9, MUTED, mono=True)

    # right panel
    rounded(draw, (492, 88, 1408, 944), 16, (17, 20, 28), LINE)
    text(draw, (518, 108), "PREVIS REPORT · " + report.meta.report_id.upper(), 9, ACCENT, mono=True)
    text(draw, (518, 126), "24시 편의점 · convenience store", 22, TEXT, bold=True)
    text(
        draw,
        (518, 158),
        "PH · TW · EU   /   personal   /   6ms   /   " + report.meta.created_at.strftime("%Y. %m. %d. %H:%M"),
        10,
        MUTED,
        mono=True,
    )
    for i, label in enumerate(("Markdown", "JSON", "세션 삭제")):
        x0 = 1112 + i * 92
        rounded(draw, (x0, 120, x0 + 84, 150), 9, (22, 26, 36), LINE)
        text(draw, (x0 + 42, 135), label, 9, TEXT_2, anchor="mm")

    # tabs
    tabs = [("개요", True), ("연출", False), ("스토리", False), ("수익", False), ("보안·법률", False)]
    x = 518
    draw.line([(518, 216), (1384, 216)], fill=LINE)
    for label, active in tabs:
        w = draw.textlength(label, font=font(11)) + 26
        text(draw, (x + 13, 190), label, 11, TEXT if active else MUTED, bold=active)
        if active:
            draw.line([(x + 12, 214), (x + w - 12, 214)], fill=ACCENT, width=2)
        x += w + 6

    # summary
    draw.rectangle([518, 234, 521, 296], fill=ACCENT)
    ko_lines = wrap(draw, report.discovery.summary_ko, 11.5, 846)
    y = 234
    for line in ko_lines[:2]:
        text(draw, (532, y), line, 11.5, TEXT)
        y += 19
    en_lines = wrap(draw, report.discovery.summary_en, 9.5, 846)[:2]
    for j, line in enumerate(en_lines):
        text(draw, (532, y + 1 + j * 14), line, 9.5, MUTED)

    # stats
    stats = [
        ("CATEGORY", "24시 편의점", "0.72 conf"),
        ("NARRATIVE LOAD", "medium", ""),
        ("RUNTIME", "21–30 sec", ""),
        ("HOOK WINDOW", "1.5 sec", ""),
        ("KEYWORDS", "9", ""),
        ("MARKETS", "PH TW EU", ""),
    ]
    x = 518
    for key, value, sub in stats:
        rounded(draw, (x, 306, x + 138, 368), 11, (22, 26, 36), LINE)
        text(draw, (x + 12, 316), key, 8, MUTED, mono=True)
        text(draw, (x + 12, 334), value, 13, TEXT, bold=True)
        if sub:
            text(draw, (x + 12, 350), sub, 8, MUTED, mono=True)
        x += 144

    # ontology
    text(draw, (518, 388), "온톨로지", 13, TEXT, bold=True)
    text(draw, (1394, 390), "agent 01", 9, MUTED, mono=True, anchor="ra")
    rows = [
        ("core object", report.discovery.ontology.core_object),
        ("cultural point", report.discovery.ontology.cultural_point),
        ("tension", report.discovery.ontology.tension),
        ("payoff", report.discovery.ontology.payoff),
    ]
    box_top = 410
    y = box_top + 12
    row_heights = []
    for key, value in rows:
        lines = wrap(draw, value, 10.5, 660)
        row_heights.append(16 * len(lines) + 14)
    box_bottom = box_top + sum(row_heights) + 8
    rounded(draw, (518, box_top, 1394, box_bottom), 11, (22, 26, 36), LINE)
    for (key, value), height in zip(rows, row_heights):
        text(draw, (530, y), key.upper(), 8, MUTED, mono=True)
        lines = wrap(draw, value, 10.5, 660)
        for j, line in enumerate(lines):
            text(draw, (700, y - 2 + j * 16), line, 10.5, TEXT_2)
        y += height
        draw.line([(530, y - 8), (1382, y - 8)], fill=(30, 36, 48))

    # hook timeline
    table_top = box_bottom + 46
    text(draw, (518, table_top - 22), "0.3초 오프닝 타임라인", 13, TEXT, bold=True)
    text(draw, (1394, table_top - 20), f"{report.discovery.hook_window_sec:g}s", 9, MUTED, mono=True, anchor="ra")
    rounded(draw, (518, table_top, 1394, 916), 11, (22, 26, 36), LINE)
    draw.rectangle([518, table_top, 1394, table_top + 34], fill=(26, 30, 41))
    for label, hx in (("t", 530), ("visual stimulus", 600), ("emotion", 940), ("curiosity", 1110)):
        text(draw, (hx, table_top + 10), label.upper(), 8, MUTED, mono=True)
    y = table_top + 44
    step = max(46, int((916 - y - 8) / max(1, len(report.discovery.hook_timeline))))
    for beat in report.discovery.hook_timeline:
        t = f"{beat.t_start:.1f}–{beat.t_end:.1f}s"
        text(draw, (530, y), t, 9, TEXT_2, mono=True)
        line = wrap(draw, beat.visual_stimulus, 9.5, 300)[0]
        text(draw, (600, y), line[:46], 9.5, TEXT_2)
        text(draw, (940, y), beat.emotion_shift[:26], 9.5, TEXT_2)
        text(draw, (1110, y), beat.curiosity_trigger[:26], 9.5, TEXT_2)
        y += step
        if y < 900:
            draw.line([(530, y - 14), (1382, y - 14)], fill=(30, 36, 48))

    # clip a little "generated" footnote for realism
    text(draw, (1394, 924), "text-only · deterministic · $0.00", 9, MUTED, mono=True, anchor="ra")

    return img


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    report = sample_report()

    arch = architecture(report)
    arch.save(OUT_DIR / "architecture.png", optimize=True)
    print("architecture.png", arch.size)

    social = social_preview()
    assert social.size == (1280, 640), social.size
    social.save(OUT_DIR / "social-preview.png", optimize=True)
    print("social-preview.png", social.size)

    dash = dashboard(report)
    dash.save(OUT_DIR / "dashboard.png", optimize=True)
    print("dashboard.png", dash.size)


if __name__ == "__main__":
    main()
