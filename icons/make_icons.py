#!/usr/bin/env python3
"""Draw the Home Screen icons (PNG) and web app manifests in this folder.

Run from the repository root:  python3 icons/make_icons.py
Needs Pillow. Only needed again if the icons change; the daily publish
does not run it. The SVG tab icons next to this script are hand written.

For each section it writes:
  <name>-180.png  iPhone/iPad Home Screen (apple-touch-icon), solid background
  <name>-192.png  Android, glyph inside the maskable safe zone
  <name>-512.png  Android, same at full size
  <name>.webmanifest
"""
import json
import math
from pathlib import Path
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
RED = (227, 6, 19)
INK = (17, 17, 17)
WHITE = (255, 255, 255)
NAMES = {  # file name: (full name, short name under the Home Screen icon)
    "sun": ("Good news", "Good news"),
    "pin": ("Henderson and Las Vegas", "Local news"),
    "calendar": ("Things to do", "Things to do"),
    "die": ("New board games", "Board games"),
    "catalog": ("Board games catalog", "Games list"),
}


def glyph(d, name, u, ox, oy):
    """Draw a glyph in a 32x32 unit box; u = pixels per unit, (ox, oy) = top left."""
    P = lambda x, y: (ox + x * u, oy + y * u)
    def box(x1, y1, x2, y2):
        a, b = P(x1, y1), P(x2, y2)
        return [a[0], a[1], b[0], b[1]]
    def line(x1, y1, x2, y2, w, fill):
        d.line([*P(x1, y1), *P(x2, y2)], fill=fill, width=round(w * u))
        for x, y in ((x1, y1), (x2, y2)):
            d.ellipse(box(x - w / 2, y - w / 2, x + w / 2, y + w / 2), fill=fill)
    if name == "sun":
        d.ellipse(box(9.5, 9.5, 22.5, 22.5), fill=RED)
        for x1, y1, x2, y2 in [(16, 2.5, 16, 6), (16, 26, 16, 29.5), (2.5, 16, 6, 16), (26, 16, 29.5, 16),
                               (6.5, 6.5, 9, 9), (23, 23, 25.5, 25.5), (6.5, 25.5, 9, 23), (23, 9, 25.5, 6.5)]:
            line(x1, y1, x2, y2, 3, RED)
    elif name == "pin":
        cx, cy, r, tip = 16, 12.3, 10, 29.5
        dist = tip - cy
        a = math.acos(r / dist)  # angle from the downward axis to the tangent point
        pts = [P(cx + r * math.sin(a), cy + r * math.cos(a)), P(cx, tip), P(cx - r * math.sin(a), cy + r * math.cos(a))]
        d.polygon(pts, fill=RED)
        d.ellipse(box(cx - r, cy - r, cx + r, cy + r), fill=RED)
        d.ellipse(box(cx - 3.8, cy - 3.8, cx + 3.8, cy + 3.8), fill=WHITE)
    elif name == "calendar":
        d.rounded_rectangle(box(3.5, 6, 28.5, 29), radius=2.5 * u, fill=INK)
        d.rounded_rectangle(box(6, 8.5, 26, 26.5), radius=0.5 * u, fill=WHITE)
        d.rounded_rectangle(box(3.5, 6, 28.5, 13), radius=2.5 * u, fill=RED)
        d.rectangle(box(3.5, 10, 28.5, 13), fill=RED)
        line(10, 3, 10, 9, 2.5, INK)
        line(22, 3, 22, 9, 2.5, INK)
        d.rectangle(box(13, 17, 19, 23), fill=RED)
    elif name == "die":
        d.rounded_rectangle(box(2, 2, 30, 30), radius=6 * u, fill=RED)
        for x, y in ((9.5, 9.5), (22.5, 9.5), (16, 16), (9.5, 22.5), (22.5, 22.5)):
            d.ellipse(box(x - 2.7, y - 2.7, x + 2.7, y + 2.7), fill=WHITE)
    elif name == "catalog":
        d.rounded_rectangle(box(5, 4, 25, 28), radius=3 * u, fill=RED)
        d.rounded_rectangle(box(5, 21, 25, 29), radius=3 * u, fill=INK)
        d.rounded_rectangle(box(7, 23, 25, 27), radius=1.5 * u, fill=WHITE)
        for y, x2 in ((9.5, 20), (14, 20), (18.5, 16)):
            line(10, y, x2, y, 2.4, WHITE)


def icon(name, size, frac):
    """Solid white square with the glyph scaled to `frac` of the side, centred."""
    S = size * 4
    img = Image.new("RGB", (S, S), WHITE)
    d = ImageDraw.Draw(img)
    g = S * frac
    glyph(d, name, g / 32, (S - g) / 2, (S - g) / 2)
    return img.resize((size, size), Image.LANCZOS)


def main():
    for name, (title, short) in NAMES.items():
        icon(name, 180, 0.72).save(HERE / f"{name}-180.png", optimize=True)
        # Android maskable icons can be cut to a circle of 80% of the side; keep the glyph inside it.
        for size in (192, 512):
            icon(name, size, 0.56).save(HERE / f"{name}-{size}.png", optimize=True)
        manifest = {
            "name": f"{title} · The Morning Sunshine",
            "short_name": short,
            "display": "browser",
            "background_color": "#ffffff",
            "theme_color": "#ffffff",
            "icons": [
                {"src": f"{name}-192.png", "sizes": "192x192", "type": "image/png", "purpose": "any maskable"},
                {"src": f"{name}-512.png", "sizes": "512x512", "type": "image/png", "purpose": "any maskable"},
            ],
        }
        (HERE / f"{name}.webmanifest").write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
