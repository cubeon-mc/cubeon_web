#!/usr/bin/env python3
"""Create the restrained bitmap artwork used by the Windows NSIS wizard."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "desktop/src-tauri/nsis"
LOGO = ROOT / "icons/bench-logo.png"
FONT = ROOT / "fonts/Inter.ttf"
SCALE = 4

DARK = (18, 26, 14)
DARK_TEXT = (232, 238, 224)
MUTED = (164, 180, 148)
ACCENT = (169, 211, 103)
LIGHT = (247, 249, 244)
INK = (25, 37, 18)
LIGHT_MUTED = (91, 106, 82)


def face(size: float, weight: int = 500):
    font = ImageFont.truetype(str(FONT), round(size * SCALE))
    try:
        font.set_variation_by_axes([weight])
    except Exception:
        pass
    return font


def logo(size: int) -> Image.Image:
    image = Image.open(LOGO).convert("RGBA")
    image.thumbnail((size * SCALE, size * SCALE), Image.Resampling.LANCZOS)
    return image


def sidebar() -> Image.Image:
    width, height = 164, 314
    image = Image.new("RGB", (width * SCALE, height * SCALE), DARK)
    draw = ImageDraw.Draw(image)
    draw.rectangle((0, (height - 2) * SCALE, width * SCALE, height * SCALE), fill=ACCENT)
    mark = logo(92)
    image.paste(mark, ((width * SCALE - mark.width) // 2, 18 * SCALE), mark)
    draw = ImageDraw.Draw(image)
    title = "Cubeon Bench"
    title_face = face(17, 700)
    first = "Cubeon "
    x = (width * SCALE - title_face.getlength(title)) / 2
    y = 124 * SCALE
    draw.text((x, y), first, font=title_face, fill=DARK_TEXT)
    draw.text((x + title_face.getlength(first), y), "Bench", font=title_face, fill=ACCENT)
    draw.rectangle((52 * SCALE, 157 * SCALE, 112 * SCALE, 158 * SCALE), fill=ACCENT)
    tagline = face(8, 500)
    draw.text((width * SCALE / 2, 177 * SCALE), "MINECRAFT TEXTURE STUDIO", font=tagline, fill=MUTED, anchor="ma")
    body = face(10, 500)
    draw.text((width * SCALE / 2, 208 * SCALE), "Textures, skins, and", font=body, fill=DARK_TEXT, anchor="ma")
    draw.text((width * SCALE / 2, 224 * SCALE), "resource packs.", font=body, fill=DARK_TEXT, anchor="ma")
    draw.text((width * SCALE / 2, 284 * SCALE), "Cubeon", font=face(8, 600), fill=MUTED, anchor="ma")
    return image.resize((width, height), Image.Resampling.LANCZOS)


def header() -> Image.Image:
    width, height = 150, 57
    image = Image.new("RGB", (width * SCALE, height * SCALE), LIGHT)
    draw = ImageDraw.Draw(image)
    draw.rectangle((0, (height - 2) * SCALE, width * SCALE, height * SCALE), fill=ACCENT)
    mark = logo(34)
    image.paste(mark, (9 * SCALE, 10 * SCALE), mark)
    draw = ImageDraw.Draw(image)
    draw.text((50 * SCALE, 13 * SCALE), "Cubeon Bench", font=face(13, 700), fill=INK)
    draw.text((50 * SCALE, 31 * SCALE), "Minecraft texture studio", font=face(7.5, 500), fill=LIGHT_MUTED)
    return image.resize((width, height), Image.Resampling.LANCZOS)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    sidebar().save(OUT / "sidebar.bmp", format="BMP")
    header().save(OUT / "header.bmp", format="BMP")
    print(f"Wrote {OUT / 'sidebar.bmp'} and {OUT / 'header.bmp'}")


if __name__ == "__main__":
    main()
