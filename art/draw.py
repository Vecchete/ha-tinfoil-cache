#!/usr/bin/env python3
"""Draws the app's icon.png and logo.png: Tinfoil at home, its heart in a house. Needs Pillow."""
import pathlib

from PIL import Image, ImageDraw, ImageFont

APP = pathlib.Path(__file__).resolve().parent.parent / "tinfoil_cache"
BLUE, DEEP = "#1fa7e0", "#0f5f8f"  # the house
PINK, DARK = "#d91c5c", "#414143"  # the heart of Tinfoil
LARGE = 1024  # drawn large, then scaled down, for smooth edges


def icon(size):
    im = Image.new("RGBA", (LARGE, LARGE), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    u = LARGE / 256
    at = lambda *xy: [(x * u, y * u) for x, y in xy]
    for left, right, bottom, top, shoulder, radius, colour in ((30, 226, 246, 18, 106, 18, BLUE), (44, 212, 232, 44, 119, 8, "white")):
        d.polygon(at((128, top), (right, shoulder), (right, 200), (left, 200), (left, shoulder)), fill=colour)
        d.rounded_rectangle([left * u, 150 * u, right * u, bottom * u], radius=radius * u, fill=colour)
    d.line(at((14, 118), (128, 16), (242, 118)), fill=DEEP, width=round(20 * u), joint="curve")
    for x in (14, 242):
        d.ellipse([(x - 10) * u, 108 * u, (x + 10) * u, 128 * u], fill=DEEP)
    # eight squares on their corner: a grid of three by three without its top one
    step, half, first = 53, 21.2, 119
    for row, squares in enumerate((((-.5, PINK), (.5, PINK)), ((-1, DARK), (0, PINK), (1, DARK)), ((-.5, DARK), (.5, DARK)), ((0, DARK),))):
        for place, colour in squares:
            x, y = 128 + place * step, first + row * step / 2
            d.polygon(at((x, y - half), (x + half, y), (x, y + half), (x - half, y)), fill=colour)
    return im.resize((size, size), Image.LANCZOS)


def logo():
    width, height, s = 640, 200, 4
    im = Image.new("RGBA", (width * s, height * s), (0, 0, 0, 0))
    im.alpha_composite(icon(180 * s), (10 * s, 10 * s))
    d = ImageDraw.Draw(im)
    font = ImageFont.truetype("DejaVuSans-Bold.ttf", 56 * s)
    d.text((212 * s, 30 * s), "Local Tinfoil", font=font, fill=BLUE)
    d.text((212 * s, 100 * s), "Cache", font=font, fill=BLUE)
    return im.resize((width, height), Image.LANCZOS)


if __name__ == "__main__":
    icon(256).save(APP / "icon.png", optimize=True)
    logo().save(APP / "logo.png", optimize=True)
