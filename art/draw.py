#!/usr/bin/env python3
"""Draws the app's icon.png and logo.png: a picture that lives in a house. Needs Pillow."""
import pathlib

from PIL import Image, ImageDraw, ImageFont

APP = pathlib.Path(__file__).resolve().parent.parent / "tinfoil_cache"
S = 4  # drawn four times as large, then scaled down, for smooth edges
BLUE, DEEP, SKY, SUN, HILL, FRONT = "#1fa7e0", "#0f5f8f", "#d8f1fb", "#ffc83d", "#5bb98c", "#2f8f68"


def icon(size):
    n = size * 2 if size > 400 else size * S
    u = n / 256
    im = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    p = lambda *xy: [(x * u, y * u) for x, y in xy]
    # the house
    d.polygon(p((128, 14), (246, 122), (10, 122)), fill=DEEP)
    d.rounded_rectangle([34 * u, 100 * u, 222 * u, 242 * u], radius=16 * u, fill=BLUE)
    d.polygon(p((128, 40), (222, 126), (34, 126)), fill=BLUE)
    # the picture in it
    x0, y0, x1, y1 = (v * u for v in (62, 116, 194, 216))
    d.rounded_rectangle([x0 - 8 * u, y0 - 8 * u, x1 + 8 * u, y1 + 8 * u], radius=12 * u, fill="white")
    view = Image.new("RGBA", (round(x1 - x0), round(y1 - y0)), SKY)
    v = ImageDraw.Draw(view)
    q = lambda *xy: [(x * u, y * u) for x, y in xy]
    v.ellipse([90 * u, 14 * u, 116 * u, 40 * u], fill=SUN)
    v.polygon(q((-10, 102), (42, 34), (94, 102)), fill=HILL)
    v.polygon(q((48, 102), (92, 52), (142, 102)), fill=FRONT)
    mask = Image.new("L", view.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, view.width - 1, view.height - 1], radius=6 * u, fill=255)
    im.paste(view, (round(x0), round(y0)), mask)
    return im.resize((size, size), Image.LANCZOS)


def logo():
    w, h = 640, 200
    im = Image.new("RGBA", (w * S, h * S), (0, 0, 0, 0))
    im.alpha_composite(icon(180 * S), (10 * S, 10 * S))
    d = ImageDraw.Draw(im)
    font = ImageFont.truetype("DejaVuSans-Bold.ttf", 56 * S)
    d.text((212 * S, 30 * S), "Local Tinfoil", font=font, fill=BLUE)
    d.text((212 * S, 100 * S), "Cache", font=font, fill=BLUE)
    return im.resize((w, h), Image.LANCZOS)


if __name__ == "__main__":
    icon(256).save(APP / "icon.png", optimize=True)
    logo().save(APP / "logo.png", optimize=True)
