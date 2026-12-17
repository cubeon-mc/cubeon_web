#!/usr/bin/env python3
"""Generate the branded NSIS sidebar/header bitmaps for Cubeon Bench."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "desktop/src-tauri/nsis"
LOGO = ROOT / "icons/bench-logo.png"
FONT = ROOT / "fonts/Inter.ttf"
SCALE = 4

BG_TOP = (14, 22, 10)
BG_BOTTOM = (24, 36, 16)
LIGHT = (240, 244, 235)
ACCENT = (178, 216, 137)
MUTED = (159, 176, 140)
MUTED_DARK = (94, 108, 82)


def font(size, weight=400):
    face = ImageFont.truetype(str(FONT), round(size * SCALE))
    try:
        face.set_variation_by_axes([weight])
    except Exception:
        pass
    return face


def text_spaced_centered(draw, center_x, y, value, face, fill, spacing):
    widths = [face.getlength(character) for character in value]
    total = sum(widths) + spacing * SCALE * (len(value) - 1)
    x = center_x - total / 2
    for character, width in zip(value, widths):
        draw.text((x, y), character, font=face, fill=fill, anchor="la")
        x += width + spacing * SCALE


def gradient(size, top, bottom):
    width, height = size
    image = Image.new("RGB", (width * SCALE, height * SCALE), top)
    draw = ImageDraw.Draw(image)
    for y in range(height * SCALE):
        ratio = y / max(1, height * SCALE - 1)
        color = tuple(round(a + (b - a) * ratio) for a, b in zip(top, bottom))
        draw.line([(0, y), (width * SCALE, y)], fill=color)
    return image


def sidebar():
    width, height = 164, 314
    image = gradient((width, height), BG_TOP, BG_BOTTOM).convert("RGBA")
    # Soft green glow behind the logo.
    glow = Image.new("RGBA", image.size, (0, 0, 0, 0))
    glow_draw = ImageDraw.Draw(glow)
    glow_draw.ellipse(
        [14 * SCALE, 6 * SCALE, 150 * SCALE, 142 * SCALE],
        fill=(120, 176, 72, 82),
    )
    glow = glow.filter(ImageFilter.GaussianBlur(18 * SCALE))
    image = Image.alpha_composite(image, glow)
    overlay = Image.new("RGBA", image.size, (0, 0, 0, 0))
    overlay_draw = ImageDraw.Draw(overlay)
    # Subtle pixel grid.
    for x in range(0, width * SCALE, 16 * SCALE):
        overlay_draw.line([(x, 0), (x, height * SCALE)], fill=(255, 255, 255, 14), width=1)
    for y in range(0, height * SCALE, 16 * SCALE):
        overlay_draw.line([(0, y), (width * SCALE, y)], fill=(255, 255, 255, 14), width=1)
    # Decorative pixel blocks near the edges.
    for column, row, alpha in [(8, 270, 42), (17, 270, 66), (17, 279, 34), (140, 38, 32), (148, 46, 24)]:
        overlay_draw.rectangle(
            [column * SCALE, row * SCALE, (column + 6) * SCALE, (row + 6) * SCALE],
            fill=(178, 216, 137, alpha),
        )
    image = Image.alpha_composite(image, overlay)
    # Logo.
    logo = Image.open(LOGO).convert("RGBA")
    logo.thumbnail((116 * SCALE, 116 * SCALE), Image.LANCZOS)
    image.alpha_composite(logo, ((width * SCALE - logo.width) // 2, 12 * SCALE))
    draw = ImageDraw.Draw(image)
    # Title: Cubeon Bench with two-tone wordmark.
    title_font = font(18.5, 800)
    first, second = "Cubeon ", "Bench"
    total = title_font.getlength(first) + title_font.getlength(second)
    x = (width * SCALE - total) / 2
    y = 143 * SCALE
    draw.text((x, y), first, font=title_font, fill=LIGHT, anchor="la")
    draw.text((x + title_font.getlength(first), y), second, font=title_font, fill=ACCENT, anchor="la")
    # Tagline.
    text_spaced_centered(draw, width * SCALE / 2, 169 * SCALE, "TEXTURE STUDIO", font(7.5, 800), MUTED, 1.8)
    draw.line(
        [(width * SCALE / 2 - 15 * SCALE, 185 * SCALE), (width * SCALE / 2 + 15 * SCALE, 185 * SCALE)],
        fill=(178, 216, 137),
        width=2 * SCALE,
    )
    body = font(10.2, 500)
    for index, line in enumerate(("Minecraft textures,", "skins & resource packs.")):
        draw.text((width * SCALE / 2, (195 + index * 15) * SCALE), line, font=body, fill=(201, 213, 191), anchor="ma")
    text_spaced_centered(draw, width * SCALE / 2, 284 * SCALE, "v0.1.0", font(7.5, 700), (124, 142, 110), 0.6)
    return image.convert("RGB").resize((width, height), Image.LANCZOS)


def header():
    width, height = 150, 57
    image = Image.new("RGBA", (width * SCALE, height * SCALE), (246, 248, 241, 255))
    draw = ImageDraw.Draw(image)
    draw.rectangle([0, 55 * SCALE, width * SCALE, 57 * SCALE], fill=ACCENT + (255,))
    logo = Image.open(LOGO).convert("RGBA")
    logo.thumbnail((38 * SCALE, 38 * SCALE), Image.LANCZOS)
    image.alpha_composite(logo, (8 * SCALE, 8 * SCALE))
    draw.text((50 * SCALE, 12 * SCALE), "Cubeon Bench", font=font(13, 800), fill=(22, 32, 16), anchor="la")
    draw.text((50 * SCALE, 29 * SCALE), "Texture & skin studio", font=font(7.4, 600), fill=MUTED_DARK, anchor="la")
    return image.convert("RGB").resize((width, height), Image.LANCZOS)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    sidebar().save(OUT / "sidebar.bmp", format="BMP")
    header().save(OUT / "header.bmp", format="BMP")
    print("Wrote", OUT / "sidebar.bmp", "and", OUT / "header.bmp")


if __name__ == "__main__":
    main()
