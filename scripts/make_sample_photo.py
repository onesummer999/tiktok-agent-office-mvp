"""Generate the synthetic sample photo used by the tests and the README example.

A real local photo would be better for a real run; this stand-in exists so the
repository has a reproducible input without shipping anyone's personal photo.
Pure Pillow, no network.
"""

from __future__ import annotations

import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "images" / "sample-input.jpg"

W, H = 1080, 1440


def _bokeh(layer: Image.Image, points, color=(255, 210, 140), r_range=(6, 16)) -> None:
    d = ImageDraw.Draw(layer, "RGBA")
    for index, (x, y) in enumerate(points):
        r = r_range[0] + (index * 7) % (r_range[1] - r_range[0])
        d.ellipse([x - r, y - r, x + r, y + r], fill=(*color, 90))
        d.ellipse([x - r // 2, y - r // 2, x + r // 2, y + r // 2], fill=(*color, 190))


def build() -> Image.Image:
    img = Image.new("RGB", (W, H), (22, 24, 31))
    d = ImageDraw.Draw(img)

    # --- room gradient (dim, cool)
    for y in range(H):
        t = y / H
        d.line([(0, y), (W, y)], fill=(int(16 + 12 * t), int(19 + 12 * t), int(26 + 14 * t)))

    # --- windows on the back wall (night street)
    win = Image.new("RGB", (W, H), (16, 19, 26))
    wd = ImageDraw.Draw(win)
    wd.rectangle([90, 150, 560, 760], fill=(24, 34, 52))
    wd.rectangle([620, 150, 990, 700], fill=(20, 29, 45))
    _bokeh(win, [(150, 300), (230, 380), (320, 250), (410, 420), (500, 330), (180, 520), (300, 600), (470, 560)], (255, 205, 130))
    _bokeh(win, [(690, 300), (760, 420), (880, 350), (940, 520), (820, 600)], (150, 200, 255), (5, 12))
    win = win.filter(ImageFilter.GaussianBlur(9))
    img.paste(win, (0, 0))
    d = ImageDraw.Draw(img)

    # window frames
    for box in ((90, 150, 560, 760), (620, 150, 990, 700)):
        d.rectangle(box, outline=(60, 66, 78), width=10)
    d.line([(325, 150), (325, 760)], fill=(58, 64, 76), width=8)
    d.line([(805, 150), (805, 700)], fill=(58, 64, 76), width=8)

    # --- fluorescent ceiling strip + its falloff
    d.rectangle([0, 0, W, 26], fill=(226, 236, 246))
    glow = Image.new("RGB", (W, H), (0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.rectangle([0, 26, W, 210], fill=(26, 30, 38))
    glow = glow.filter(ImageFilter.GaussianBlur(40))
    img = Image.blend(img, Image.blend(img, glow, 0.5), 0.55)
    d = ImageDraw.Draw(img)

    # --- counter
    counter_top = 820
    d.rectangle([0, counter_top, W, H], fill=(104, 74, 48))
    d.rectangle([0, counter_top, W, counter_top + 34], fill=(150, 110, 72))
    d.rectangle([0, counter_top + 34, W, counter_top + 42], fill=(74, 52, 34))
    # wood grain
    for i in range(0, W, 74):
        d.line([(i, counter_top + 60), (i + 40, counter_top + 58)], fill=(92, 66, 42), width=2)
    for x in range(20, W, 160):
        d.line([(x, counter_top + 8), (x + 90, counter_top + 6)], fill=(166, 124, 84), width=2)

    # --- shadow pool under objects
    shadow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sd = ImageDraw.Draw(shadow)
    sd.ellipse([180, 1180, 900, 1330], fill=(0, 0, 0, 110))
    shadow = shadow.filter(ImageFilter.GaussianBlur(26))
    img = Image.alpha_composite(img.convert("RGBA"), shadow).convert("RGB")
    d = ImageDraw.Draw(img)

    # --- cup ramen (hero, left)
    cup = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    cd = ImageDraw.Draw(cup)
    body = [300, 900, 660, 1290]
    cd.polygon([(300, 900), (660, 900), (690, 1280), (270, 1280)], fill=(214, 58, 34))
    cd.polygon([(300, 900), (660, 900), (652, 1010), (308, 1010)], fill=(236, 226, 208))
    cd.rectangle([290, 1262, 700, 1296], fill=(176, 44, 26))
    cd.ellipse([290, 872, 670, 942], fill=(244, 236, 222))
    cd.ellipse([312, 888, 648, 926], fill=(178, 128, 72))
    # lid peeled back
    cd.polygon([(330, 886), (560, 860), (600, 782), (372, 800)], fill=(238, 230, 216))
    # label band
    cd.rectangle([316, 1040, 664, 1102], fill=(246, 238, 224))
    cd.text((352, 1058), "RAMYUN", fill=(190, 46, 28))
    img = Image.alpha_composite(img.convert("RGBA"), cup).convert("RGB")
    d = ImageDraw.Draw(img)

    # steam
    steam = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    std = ImageDraw.Draw(steam)
    for cx, amp, phase in ((420, 34, 0.0), (500, 26, 1.4), (566, 30, 2.6)):
        pts = []
        for step in range(0, 190, 5):
            y = 880 - step
            x = cx + math.sin(step / 26 + phase) * amp * (0.4 + step / 220)
            pts.append((x, y))
        std.line(pts, fill=(238, 242, 248, 90), width=13)
    steam = steam.filter(ImageFilter.GaussianBlur(7))
    img = Image.alpha_composite(img.convert("RGBA"), steam).convert("RGB")
    d = ImageDraw.Draw(img)

    # --- triangle kimbap package (right)
    kimbap = [(760, 1240), (900, 1268), (846, 1110)]
    d.polygon(kimbap, fill=(30, 44, 38))
    d.polygon([(782, 1236), (884, 1258), (843, 1132)], fill=(248, 248, 242))
    d.polygon([(800, 1232), (866, 1247), (841, 1176)], fill=(44, 62, 48))
    d.line([(846, 1110), (846, 1082)], fill=(60, 90, 70), width=6)
    d.line([(724, 1180), (742, 1188)], fill=(180, 190, 190), width=5)
    d.line([(716, 1196), (736, 1204)], fill=(180, 190, 190), width=5)

    # --- chopsticks on a paper rest (bottom left)
    d.line([(150, 1330), (330, 1268)], fill=(196, 160, 110), width=9)
    d.line([(160, 1348), (340, 1286)], fill=(186, 150, 102), width=9)
    d.rectangle([300, 1272, 356, 1290], fill=(238, 232, 214))

    # --- price sticker on the counter (reads as data, no brand)
    d.rectangle([700, 1330, 930, 1402], fill=(246, 240, 206))
    d.rectangle([700, 1330, 930, 1402], outline=(196, 182, 140), width=2)
    d.text((720, 1344), "CUP RAMYUN", fill=(70, 66, 52))
    d.text((720, 1368), "1,200", fill=(70, 66, 52))

    # --- phone face-down (subtle, edge only)
    d.rectangle([980, 1120, 1060, 1300], fill=(26, 28, 34))
    d.rectangle([986, 1128, 1054, 1292], fill=(18, 20, 26))

    # --- phone-camera look: vignette, grain, tiny chromatic softness
    vignette = Image.new("L", (W, H), 0)
    vd = ImageDraw.Draw(vignette)
    vd.ellipse([-260, -220, W + 260, H + 220], fill=255)
    vignette = vignette.filter(ImageFilter.GaussianBlur(180))
    dark = Image.new("RGB", (W, H), (6, 7, 10))
    img = Image.composite(img, dark, vignette)

    img = img.filter(ImageFilter.GaussianBlur(1.6))
    noise = Image.effect_noise((W, H), 16).convert("L")
    img = Image.blend(img, Image.merge("RGB", (noise, noise, noise)), 0.05)

    # warm grade + slight cyan shadows
    r, g, b = img.split()
    r = r.point(lambda v: min(255, int(v * 1.04 + 4)))
    b = b.point(lambda v: min(255, int(v * 1.02 + 2)))
    return Image.merge("RGB", (r, g, b))


def main() -> None:
    img = build()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    img.save(OUT, format="JPEG", quality=88, optimize=True)
    print(f"wrote {OUT.relative_to(ROOT)} ({OUT.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
