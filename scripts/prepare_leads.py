"""Prepare the five team-lead portraits for the web (offline, Pillow only).

    python scripts/prepare_leads.py --src /path/to/generated/portraits

For every lead in ``src/leads.py``:

* the flat white studio background is flood-filled from the borders (so white
  clothing inside the silhouette is left alone),
* that area is replaced with the cream the lead card uses, feathered by 1px so
  the cut-out edge does not show a white halo,
* the picture is resized to 600px wide and written as a progressive JPEG.

Output: ``static/img/leads/<lead.image>`` — typically ~40–90 KB each instead of
the ~2 MB originals. Only the files named in ``src/leads.py`` are produced, so
the unused Korean-writer variant is never copied into the repository.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.leads import LEADS  # noqa: E402

CREAM = (247, 242, 231)   # must match --card-paper in static/css/dashboard.css
SENTINEL = (1, 2, 3)      # colour that certainly never appears in a photo
WHITE_THRESHOLD = 30      # flood-fill tolerance from the border


def cut_background(image: Image.Image) -> Image.Image:
    """Replace the border-connected near-white studio backdrop with cream."""
    rgb = image.convert("RGB")
    marked = rgb.copy()
    width, height = marked.size
    draw = ImageDraw.Draw(marked)
    for corner in ((0, 0), (width - 1, 0), (0, height - 1), (width - 1, height - 1)):
        pixel = marked.getpixel(corner)
        if min(pixel) >= 255 - WHITE_THRESHOLD - 20:
            ImageDraw.floodfill(marked, corner, SENTINEL, thresh=WHITE_THRESHOLD)

    # mask = pixels the flood fill reached (all three sentinel channels agree)
    masks = [band.point(lambda v, want=want: 255 if v == want else 0) for band, want in zip(marked.split(), SENTINEL)]
    mask = masks[0]
    for extra in masks[1:]:
        mask = Image.composite(mask, Image.new("L", mask.size, 0), extra)
    mask = mask.filter(ImageFilter.GaussianBlur(1.0))

    cream = Image.new("RGB", rgb.size, CREAM)
    return Image.composite(cream, rgb, mask)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--src", required=True, help="folder holding the generated PNG portraits")
    parser.add_argument("--width", type=int, default=600)
    parser.add_argument("--quality", type=int, default=84)
    args = parser.parse_args()

    source = Path(args.src)
    out_dir = ROOT / "static" / "img" / "leads"
    out_dir.mkdir(parents=True, exist_ok=True)

    total = 0
    for lead in LEADS:
        png = source / (Path(lead.image).stem + ".png")
        if not png.exists():
            print(f"missing {png}")
            return 1
        image = cut_background(Image.open(png))
        ratio = args.width / image.width
        image = image.resize((args.width, round(image.height * ratio)), Image.LANCZOS)
        target = out_dir / lead.image
        image.save(target, "JPEG", quality=args.quality, optimize=True, progressive=True)
        size = target.stat().st_size
        total += size
        print(f"{target.relative_to(ROOT)}  {image.width}x{image.height}  {size / 1024:.0f} KB")

    print(f"total {total / 1024:.0f} KB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
