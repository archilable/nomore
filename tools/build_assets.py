#!/usr/bin/env python3
"""Generate social/OG images and icons into src/images/og + src/static.

Run this when the hero photo, wordmark or location lines change:
    python3 work/nomore-site/tools/build_assets.py

Requirements (only for this helper): Pillow and fonttools.
The generated files are committed in src/ so build.py itself needs only the
Python standard library.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
DATA = json.loads((ROOT / "data" / "site.json").read_text(encoding="utf-8"))
SRC = ROOT / "src"
OG_DIR = SRC / "images" / "og"
STATIC = SRC / "static"

FONTS = {
    "bodoni": "/workspace/.local/share/fonts/BodoniModa-VF.ttf",
    "noto_serif_medium": "/workspace/.local/share/fonts/NotoSerifKR-Medium.ttf",
    "pretendard_medium": "/workspace/.local/share/fonts/Pretendard-Medium.otf",
    "noto_serif_cjk": "/usr/share/fonts/pickle-hwp/NotoSerifCJKkr-Regular.ttf",
}

OFF_WHITE = (244, 243, 239)
STONE = (200, 202, 199)   # #C8CAC7
INK = (34, 36, 34)        # #222422


def font(path: str, size: int, axes=None) -> ImageFont.FreeTypeFont:
    f = ImageFont.truetype(path, size)
    if axes is not None:
        try:
            f.set_variation_by_axes(axes)
        except Exception:
            pass
    return f


def tracked_text_width(text: str, fnt, tracking: float) -> float:
    return sum(fnt.getlength(ch) for ch in text) + tracking * max(0, len(text) - 1)


def draw_tracked(draw: ImageDraw.ImageDraw, x: float, y: float, text: str, fnt, fill, tracking: float, anchor: str = "l") -> float:
    total = tracked_text_width(text, fnt, tracking)
    cur = x - total if anchor == "r" else x
    for ch in text:
        draw.text((cur, y), ch, font=fnt, fill=fill, anchor="ls")
        cur += fnt.getlength(ch) + tracking
    return total


def make_og(lang: str) -> None:
    W, H = 1200, 630
    hero = Image.open(SRC / "images" / "hero-rooftop-dusk.jpg").convert("RGB")
    sw, sh = hero.size
    # cover-crop to 1200x630, vertical focus ~56% like the hero CSS
    target_ratio = W / H
    if sw / sh > target_ratio:  # source wider than target -> crop sides
        new_w = int(round(sh * target_ratio))
        x0 = int(round((sw - new_w) * 0.5))
        box = (x0, 0, x0 + new_w, sh)
    else:  # source taller -> crop top/bottom around 56%
        new_h = int(round(sw / target_ratio))
        y0 = int(round((sh - new_h) * 0.56))
        box = (0, y0, sw, y0 + new_h)
    base = hero.crop(box).resize((W, H), Image.LANCZOS).convert("RGBA")

    # Hero-like scrim: dark top + stronger bottom gradient for legibility
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    px = overlay.load()
    stops = [(0.0, 0.44), (0.24, 0.10), (0.48, 0.0), (0.68, 0.28), (1.0, 0.78)]
    for y in range(H):
        t = y / (H - 1)
        a = 0.0
        for i in range(len(stops) - 1):
            t0, a0 = stops[i]
            t1, a1 = stops[i + 1]
            if t0 <= t <= t1:
                k = (t - t0) / (t1 - t0)
                a = a0 + (a1 - a0) * k
                break
        alpha = int(round(a * 255))
        for x in range(W):
            px[x, y] = (14, 15, 14, alpha)
    img = Image.alpha_composite(base, overlay)
    draw = ImageDraw.Draw(img)

    # Fonts
    f_eyebrow = font(FONTS["pretendard_medium"], 20)
    f_word = font(FONTS["bodoni"], 196, axes=[500, 11])
    f_slogan = font(FONTS["bodoni"], 32, axes=[400, 11])
    if lang == "ja":
        f_loc = font(FONTS["noto_serif_cjk"], 23)
    else:
        f_loc = font(FONTS["noto_serif_medium"], 23)
    f_cap = font(FONTS["pretendard_medium"], 15)

    left = 72
    right = W - 72

    # Eyebrow
    draw_tracked(draw, left, 326, "RED BRICK HOUSE #1 · YEONHUI-DONG, SEOUL", f_eyebrow,
                 (244, 243, 239, 232), 4.0)

    # Wordmark
    draw.text((left - 6, 508), "nomore", font=f_word, fill=OFF_WHITE + (255,), anchor="ls")

    # Hairline rule
    draw.line([(left, 538), (left + 548, 538)], fill=(244, 243, 239, 100), width=1)

    # Slogan + localized location
    x = left
    w_slogan = draw_tracked(draw, x, 590, "nothing is more", f_slogan, OFF_WHITE + (255,), 0.8)
    loc = DATA["i18n"][lang]["hero"]["location"]
    draw.text((x + w_slogan + 26, 589), loc, font=f_loc, fill=(244, 243, 239, 224), anchor="ls")

    # Small caption bottom right (matches the hero caption)
    draw_tracked(draw, right, 590, "NOMORE WANDER — ROOFTOP, DUSK", f_cap, (244, 243, 239, 196), 3.0, anchor="r")

    OG_DIR.mkdir(parents=True, exist_ok=True)
    out = SRC / DATA["site"]["ogImage"][lang]
    img.convert("RGB").save(out, "JPEG", quality=88, optimize=True, progressive=True)
    print(f"  {out.relative_to(ROOT)}  {out.stat().st_size / 1024:.1f} KB")


def centered_glyph_layer(size: int, text: str, font_path: str, axes, color, scale: float):
    """Return a transparent square RGBA layer with `text` optically centred."""
    ss = 4
    S = size * ss
    layer = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    fnt = font(font_path, int(S * scale), axes=axes)
    bbox = d.textbbox((0, 0), text, font=fnt, anchor="ls")
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    x = (S - tw) / 2 - bbox[0]
    y = (S - th) / 2 - bbox[1]
    d.text((x, y), text, font=fnt, fill=color, anchor="ls")
    return layer.resize((size, size), Image.LANCZOS)


def make_square_icon(size: int, out: Path) -> None:
    bg = Image.new("RGBA", (size, size), STONE + (255,))
    glyph = centered_glyph_layer(size, "n", FONTS["bodoni"], [500, 11], INK + (255,), 0.74)
    # optical lift: Bodoni 'n' x-height sits slightly low when centered on ink box
    img = Image.alpha_composite(bg, glyph)
    img.convert("RGB").save(out, "PNG", optimize=True)
    print(f"  {out.relative_to(ROOT)}  {size}x{size}  {out.stat().st_size / 1024:.1f} KB")


def make_favicon_frame(size: int) -> Image.Image:
    ss = 4
    S = size * ss
    canvas = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(canvas)
    d.ellipse([0, 0, S - 1, S - 1], fill=STONE + (255,))
    glyph = centered_glyph_layer(S, "n", FONTS["bodoni"], [500, 11], INK + (255,), 0.68)
    canvas = Image.alpha_composite(canvas, glyph)
    return canvas.resize((size, size), Image.LANCZOS)


def make_favicon_svg(out: Path) -> None:
    """Small circle + lowercase Bodoni 'n' as an outline path (no font needed)."""
    try:
        from fontTools.ttLib import TTFont
        from fontTools.varLib.instancer import instantiateVariableFont
        from fontTools.pens.boundsPen import BoundsPen
        from fontTools.pens.svgPathPen import SVGPathPen
        from fontTools.pens.transformPen import TransformPen
        from fontTools.misc.transform import Transform

        vf = TTFont(FONTS["bodoni"])
        inst = instantiateVariableFont(vf, {"wght": 500, "opsz": 11}, inplace=True)
        gname = inst.getBestCmap()[ord("n")]
        glyphs = inst.getGlyphSet()
        glyph = glyphs[gname]
        bp = BoundsPen(glyphs)
        glyph.draw(bp)
        xmin, ymin, xmax, ymax = bp.bounds
        gw, gh = xmax - xmin, ymax - ymin
        box_w, box_h = 26.0, 24.0
        scale = min(box_w / gw, box_h / gh)
        # target centre in 64x64 viewBox
        cx, cy = 32.0, 33.2
        tx = cx - (xmin + gw / 2) * scale
        ty = cy + (ymin + gh / 2) * scale
        pen = SVGPathPen(glyphs)
        tpen = TransformPen(pen, Transform(scale, 0, 0, -scale, tx, ty))
        glyph.draw(tpen)
        d = pen.getCommands()
        d = re.sub(r"(\d+\.\d{2})\d+", r"\1", d)
        svg = (
            '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">\n'
            '  <circle cx="32" cy="32" r="32" fill="#C8CAC7"/>\n'
            f'  <path fill="#222422" d="{d}"/>\n'
            '</svg>\n'
        )
    except Exception as exc:  # pragma: no cover - fontTools is available in this workspace
        print(f"  (fontTools unavailable for SVG path: {exc}; using <text>)")
        svg = (
            '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">\n'
            '  <circle cx="32" cy="32" r="32" fill="#C8CAC7"/>\n'
            '  <text x="32" y="45" text-anchor="middle" font-family="Georgia, \'Times New Roman\', serif" '
            'font-size="42" fill="#222422">n</text>\n'
            '</svg>\n'
        )
    out.write_text(svg, encoding="utf-8")
    print(f"  {out.relative_to(ROOT)}  {out.stat().st_size} bytes")


def main() -> None:
    OG_DIR.mkdir(parents=True, exist_ok=True)
    (STATIC / "icons").mkdir(parents=True, exist_ok=True)

    print("OG images (1200x630):")
    for lang in ("ko", "en", "ja"):
        make_og(lang)

    print("Icons:")
    make_square_icon(180, STATIC / "apple-touch-icon.png")
    make_square_icon(192, STATIC / "icons" / "icon-192.png")
    make_square_icon(512, STATIC / "icons" / "icon-512.png")

    frames = [make_favicon_frame(s) for s in (16, 32, 48)]
    frames[0].save(
        STATIC / "favicon.ico",
        format="ICO",
        sizes=[(16, 16), (32, 32), (48, 48)],
        append_images=frames[1:],
    )
    print(f"  src/static/favicon.ico  { (STATIC / 'favicon.ico').stat().st_size } bytes")
    make_favicon_svg(STATIC / "favicon.svg")


if __name__ == "__main__":
    main()
