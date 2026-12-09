"""Offline photo measurements — the visual half of the input.

Only aggregate statistics are produced (palette, exposure, contrast, edge
density, light temperature). No face detection, no OCR, no identity inference:
the pipeline must be able to describe a scene without recognising anyone in it.
"""

from __future__ import annotations

from PIL import Image, ImageFilter, ImageStat

NAMED_COLORS: tuple[tuple[str, tuple[int, int, int]], ...] = (
    ("black", (0, 0, 0)),
    ("charcoal", (48, 48, 52)),
    ("grey", (128, 128, 128)),
    ("silver", (192, 192, 192)),
    ("white", (248, 248, 248)),
    ("cream", (245, 234, 208)),
    ("beige", (214, 190, 158)),
    ("brown", (110, 74, 46)),
    ("red", (200, 45, 45)),
    ("orange", (238, 130, 50)),
    ("amber", (240, 180, 70)),
    ("yellow", (235, 225, 90)),
    ("lime", (150, 200, 70)),
    ("green", (50, 140, 80)),
    ("teal", (40, 150, 145)),
    ("cyan", (90, 200, 220)),
    ("sky", (120, 175, 225)),
    ("blue", (45, 80, 190)),
    ("navy", (25, 35, 80)),
    ("violet", (120, 80, 180)),
    ("pink", (235, 150, 175)),
    ("magenta", (200, 60, 140)),
)


def _nearest_color(rgb: tuple[int, int, int]) -> str:
    r, g, b = rgb
    best_name, best_dist = "grey", float("inf")
    for name, (nr, ng, nb) in NAMED_COLORS:
        dist = (r - nr) ** 2 + (g - ng) ** 2 + (b - nb) ** 2
        if dist < best_dist:
            best_name, best_dist = name, dist
    return best_name


def _palette(image: Image.Image, count: int = 4) -> tuple[list[str], list[str]]:
    small = image.convert("RGB").resize((120, 120))
    quantized = small.quantize(colors=count, method=Image.Quantize.MEDIANCUT)
    paletted = quantized.convert("RGB")
    colors = paletted.getcolors(maxcolors=count * 4) or []
    colors.sort(key=lambda item: item[0], reverse=True)
    hexes: list[str] = []
    names: list[str] = []
    for _count, rgb in colors[:count]:
        hexes.append("#{:02x}{:02x}{:02x}".format(*rgb))
        name = _nearest_color(rgb)
        if name not in names:
            names.append(name)
    return hexes, names


def _light_profile(brightness: float, warmth: float, saturation: float, edge_density: float) -> tuple[str, float]:
    """Heuristic, deliberately coarse: it describes light, not identity."""
    if brightness < 0.20:
        return "night exterior, isolated point light sources", 0.62
    if brightness < 0.34 and warmth > 0.03:
        return "dim warm interior, single-source tungsten", 0.68
    if brightness >= 0.55 and warmth <= -0.03 and saturation < 0.42:
        return "indoor fluorescent, cool even coverage", 0.74
    if brightness >= 0.58 and warmth >= 0.05:
        return "daylight, warm (late afternoon)", 0.72
    if brightness >= 0.5 and -0.03 < warmth < 0.05:
        return "overcast or neutral window daylight", 0.66
    if 0.3 <= brightness < 0.55 and warmth >= 0.04:
        return "mixed interior light, tungsten plus spill", 0.6
    if edge_density > 0.55 and brightness < 0.5:
        return "busy mixed light, high detail density", 0.55
    return "indoor ambient light, unspecified", 0.5


def analyze_photo(image: Image.Image) -> dict:
    """Return aggregate measurements consumed by :class:`PhotoSignals`."""
    rgb = image.convert("RGB")
    width, height = rgb.size
    thumb = rgb.resize((256, 256))

    gray = thumb.convert("L")
    luminance = ImageStat.Stat(gray)
    brightness = max(0.0, min(1.0, luminance.mean[0] / 255.0))
    contrast = max(0.0, min(1.0, luminance.stddev[0] / 96.0))

    hsv = thumb.convert("HSV")
    saturation = max(0.0, min(1.0, ImageStat.Stat(hsv).mean[1] / 255.0))

    channel_means = ImageStat.Stat(thumb).mean
    warmth = max(-1.0, min(1.0, (channel_means[0] - channel_means[2]) / 128.0))

    edges = gray.filter(ImageFilter.FIND_EDGES)
    edge_density = max(0.0, min(1.0, (ImageStat.Stat(edges).mean[0] / 255.0) * 4.5))

    # Vertical brightness gradient: a much brighter top half usually means a window
    # or backlight behind the subject.
    top = gray.crop((0, 0, 256, 128))
    bottom = gray.crop((0, 128, 256, 256))
    top_mean = ImageStat.Stat(top).mean[0]
    bottom_mean = ImageStat.Stat(bottom).mean[0]
    if top_mean - bottom_mean > 28:
        gradient = "top-heavy light: window or backlight behind the subject"
    elif bottom_mean - top_mean > 28:
        gradient = "bottom-heavy light: table lamp or screen light from below"
    else:
        gradient = "even vertical light distribution"

    palette_hex, palette_names = _palette(rgb)
    light_profile, light_confidence = _light_profile(brightness, warmth, saturation, edge_density)

    aspect = width / height
    if aspect > 1.08:
        orientation = "landscape"
        composition = "horizontal frame; centre-lock the subject before a 9:16 crop"
    elif aspect < 0.92:
        orientation = "portrait"
        composition = "vertical frame; keep subject on the lower third and reserve top 18% for captions"
    else:
        orientation = "square"
        composition = "square frame; centre-weighted composition, symmetrical props read best"

    return {
        "width": width,
        "height": height,
        "aspect_ratio": round(aspect, 3),
        "orientation": orientation,
        "brightness": round(brightness, 3),
        "contrast": round(contrast, 3),
        "saturation": round(saturation, 3),
        "warmth": round(warmth, 3),
        "edge_density": round(edge_density, 3),
        "light_profile": light_profile,
        "light_confidence": light_confidence,
        "dominant_colors": palette_hex,
        "color_names": palette_names,
        "composition_hint": f"{composition}; {gradient}",
        "visual_busyness": "high" if edge_density > 0.55 else "medium" if edge_density > 0.3 else "low",
    }
