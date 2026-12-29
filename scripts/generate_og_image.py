"""Generate the OpenGraph share image (1200x630) for conduit.direct.

The card repeats the home page hero: the app name, its line and one more line
of copy on the left, and on the right Conduit's Dashboards on a Mac, an iPad
and an iPhone.

- Text is SF Pro, the same family as the site.
- The devices are images/hero-devices.png, the image the hero uses (cut from
  the Conduit 3.1 App Store screenshots).

Output: images/og-card-3-1.png (served as assets/img/og-card-3-1.png). Link
previews and browsers cache the picture by its URL, so give a new picture a new
file name: change OUT here and `_og_image_default` in overrides/main.html, and
point the link images/og-card.png at the new file. That link keeps the first
address working for previews made before.

Needs macOS for the system font and Pillow. Re-run after editing:

    python scripts/generate_og_image.py
"""
from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
IMAGES = ROOT / "images"
OUT = IMAGES / "og-card-3-1.png"

# Drawn at 2x, saved at 1200x630.
W, H = 2400, 1260

# Colors from docs/assets/css/conduit.css.
BG = (245, 245, 247)
LABEL = (29, 29, 31)
LABEL2 = (110, 110, 115)
BLUE = (0, 122, 255)

SF_PRO = "/System/Library/Fonts/SFNS.ttf"

TAGLINE = ("Your robot,", "on every screen.")
SUBTITLE = ("ROS 2 Dashboards and sensors", "on iPhone, iPad and Mac.")


def font(path: str, size: int, weight: str = "Regular") -> ImageFont.FreeTypeFont:
    """A system variable font at a named weight."""
    f = ImageFont.truetype(path, size)
    try:
        f.set_variation_by_name(weight)
    except (OSError, ValueError):
        pass
    return f


def rounded(img: Image.Image, radius: float) -> Image.Image:
    mask = Image.new("L", img.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, img.width - 1, img.height - 1), radius=radius, fill=255)
    img.putalpha(mask)
    return img


def lines(d: ImageDraw.ImageDraw, x: int, y: int, rows: tuple[str, ...], f: ImageFont.FreeTypeFont,
          fill: tuple[int, int, int], pitch: int) -> int:
    """Draw rows from a top-left corner; return the y below the last row."""
    for row in rows:
        b = d.textbbox((0, 0), row, font=f)
        d.text((x - b[0], y - b[1]), row, font=f, fill=fill)
        y += pitch
    return y


def build() -> None:
    canvas = Image.new("RGBA", (W, H), BG + (255,))
    d = ImageDraw.Draw(canvas)

    # App icon and name
    left, top = 120, 250
    icon = rounded(Image.open(IMAGES / "app_icon.png").convert("RGBA").resize((128, 128), Image.LANCZOS), 128 * 0.225)
    canvas.alpha_composite(icon, (left, top))
    name = font(SF_PRO, 104, "Bold")
    nb = d.textbbox((0, 0), "Conduit", font=name)
    d.text((left + icon.width + 30 - nb[0], top + (icon.height - (nb[3] - nb[1])) // 2 - nb[1]),
           "Conduit", font=name, fill=LABEL)

    # The hero's line, then one line of copy
    y = lines(d, left, top + icon.height + 90, TAGLINE, font(SF_PRO, 96, "Bold"), LABEL, 118)
    lines(d, left, y + 40, SUBTITLE, font(SF_PRO, 50), LABEL2, 66)

    foot = font(SF_PRO, 40, "Semibold")
    fb = d.textbbox((0, 0), "conduit.direct", font=foot)
    d.text((left - fb[0], H - 150 - fb[1]), "conduit.direct", font=foot, fill=BLUE)

    # The devices, as in the hero
    devices = Image.open(IMAGES / "hero-devices.png").convert("RGBA")
    dw = 1340
    devices = devices.resize((dw, round(devices.height * dw / devices.width)), Image.LANCZOS)
    canvas.alpha_composite(devices, (W - dw - 70, (H - devices.height) // 2))

    canvas.convert("RGB").resize((1200, 630), Image.LANCZOS).save(OUT, "PNG", optimize=True)
    print(f"wrote {OUT.relative_to(ROOT)} ({OUT.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    build()
