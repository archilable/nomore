#!/usr/bin/env python3
"""Regenerate the self-hosted WOFF2 subsets in src/fonts/.

Usually you do NOT need to run this: the generated .woff2 files and license
notices are committed in src/fonts/ and build.py only copies them. Run this
when you add copy with new characters (Hangul / kana / kanji / special Latin)
or switch fonts. Recommended sequence after editing copy:

    python3 build.py
    python3 scripts/collect_font_chars.py    # updates data/font-chars.json
    python3 tools/build_fonts.py
    python3 build.py

Requirements (only for this helper):
    pip install fonttools brotli      # pyftsubset comes with fonttools

Source fonts (all SIL Open Font License 1.1):
    Bodoni Moda VF        : /workspace/.local/share/fonts/BodoniModa-VF.ttf
    Noto Serif KR Regular : /usr/share/fonts/pickle-hwp/NotoSerifCJKkr-Regular.ttf
    Noto Serif KR Medium  : /workspace/.local/share/fonts/NotoSerifKR-Medium.ttf
                            (Google Fonts static Medium, downloaded once if missing)
    Noto Serif CJK KR     : /usr/share/fonts/pickle-hwp/NotoSerifCJKkr-Regular.ttf
                            (Japanese fallback subset, family "Noto Serif JP")
    Pretendard            : /workspace/.local/share/fonts/Pretendard-{Regular,Medium}.otf

Design decisions:
  * Bodoni Moda's optical-size axis is pinned to opsz=11 (the default / named
    Regular instance used by the approved Pickle mockup). CSS also sets
    font-optical-sizing:none. Without this, large display type becomes a thin
    high-contrast Didone (opsz 96) and no longer matches the approved look.
  * Korean serif = Noto Serif KR (Regular 400 + Medium 500) — chosen by CEO
    over Hahmlet. Hahmlet files/rules were removed.
  * Only glyph ranges actually used are kept, with `unicode-range` splits in
    src/styles.css; total WOFF2 size stays well under 300 KB.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "src" / "fonts"
DATA = ROOT / "data" / "site.json"
USAGE = ROOT / "data" / "font-chars.json"

MEDIUM_URL = (
    "https://fonts.gstatic.com/s/notoserifkr/v32/"
    "3JnoSDn90Gmq2mr3blnHaTZXbOtLJDvui3JOncjUeM52.ttf"
)

SOURCES = {
    "bodoni": Path("/workspace/.local/share/fonts/BodoniModa-VF.ttf"),
    "noto_regular": Path("/usr/share/fonts/pickle-hwp/NotoSerifCJKkr-Regular.ttf"),
    "noto_medium": Path("/workspace/.local/share/fonts/NotoSerifKR-Medium.ttf"),
    "noto_cjk": Path("/usr/share/fonts/pickle-hwp/NotoSerifCJKkr-Regular.ttf"),
    "pretendard_regular": Path("/workspace/.local/share/fonts/Pretendard-Regular.otf"),
    "pretendard_medium": Path("/workspace/.local/share/fonts/Pretendard-Medium.otf"),
}

# Must stay in sync with src/styles.css @font-face rules.
LATIN_RANGES = [(0x0000, 0x024F), (0x1E00, 0x1EFF), (0x2000, 0x206F),
                (0x20A0, 0x20CF), (0x2190, 0x21FF), (0x2200, 0x22FF),
                (0x25A0, 0x25FF), (0xFEFF, 0xFEFF), (0xFFFD, 0xFFFD)]
KOREAN_RANGES = [(0x1100, 0x11FF), (0x3130, 0x318F), (0xAC00, 0xD7A3)]
CJK_RANGES = [(0x3000, 0x30FF), (0x31F0, 0x31FF), (0x3400, 0x4DBF),
              (0x4E00, 0x9FFF), (0xFF00, 0xFFEF)]

EXTRA_PUNCT = "₩–—·©“”’…↗"
STALE_FILES = ("Hahmlet-latin.woff2", "Hahmlet-korean.woff2", "NotoSerifJP-subset.woff2",
               # rev3: these four subsets gained new glyphs; renamed to -v2 so the
               # 1-year immutable /fonts/* cache serves the new files to returning visitors.
               "NotoSerifKR-Regular-korean.woff2", "NotoSerifJP-Regular.woff2",
               "Pretendard-Regular-korean.woff2", "Pretendard-Medium-korean.woff2",
               # rev4: walk notes (DESIGNTRIP, 마나스/오쿠라/위어도우/우동카덴) added glyphs;
               # these five changed -> -v3 (unchanged files keep their rev3 names).
               "BodoniModa-latin.woff2", "NotoSerifKR-Regular-korean-v2.woff2",
               "NotoSerifKR-Medium-korean.woff2", "NotoSerifJP-Regular-v2.woff2",
               "Pretendard-Medium-korean-v2.woff2")


def in_ranges(cp: int, ranges) -> bool:
    return any(lo <= cp <= hi for lo, hi in ranges)


def collect_strings(obj, out: list[str]) -> None:
    if isinstance(obj, str):
        out.append(obj)
    elif isinstance(obj, dict):
        for v in obj.values():
            collect_strings(v, out)
    elif isinstance(obj, list):
        for v in obj:
            collect_strings(v, out)


def collect_site_chars() -> set[str]:
    data = json.loads(DATA.read_text(encoding="utf-8"))
    strings: list[str] = []
    collect_strings(data, strings)
    dist = ROOT / "dist"
    if dist.exists():
        for p in sorted(dist.rglob("*.html")):
            strings.append(p.read_text(encoding="utf-8", errors="ignore"))
    chars = set("".join(strings))
    chars |= set(chr(i) for i in range(0x20, 0x7F))
    chars |= set(EXTRA_PUNCT)
    return chars


def load_usage() -> dict[str, str]:
    if USAGE.exists():
        try:
            return json.loads(USAGE.read_text(encoding="utf-8")).get("buckets", {})
        except Exception:
            pass
    return {}


def ensure_medium() -> Path:
    path = SOURCES["noto_medium"]
    if path.exists():
        return path
    print(f"Downloading Noto Serif KR Medium -> {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    req = urllib.request.Request(MEDIUM_URL, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=60) as r, open(path, "wb") as f:
        shutil.copyfileobj(r, f)
    return path


def instantiate_bodoni_opsz11(tmpdir: Path) -> Path:
    """Pin the optical-size axis to 11 (approved mockup) while keeping wght 400-900."""
    from fontTools.ttLib import TTFont
    from fontTools.varLib.instancer import instantiateVariableFont

    vf = TTFont(str(SOURCES["bodoni"]))
    inst = instantiateVariableFont(vf, {"opsz": 11}, inplace=False)
    out = tmpdir / "BodoniModa-opsz11-VF.ttf"
    inst.save(str(out))
    return out


def run_subset(src: Path, text: str, out_name: str, layout_features: str = "") -> int:
    if not src.exists():
        raise SystemExit(f"missing source font: {src}")
    out = OUT_DIR / out_name
    cmd = [
        "pyftsubset", str(src),
        "--text=" + text,
        "--output-file=" + str(out),
        "--flavor=woff2",
        "--no-hinting",
        "--layout-features=" + layout_features,
        "--notdef-outline",
        "--name-IDs=*",
        "--drop-tables+=DSIG",
    ]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        cmd[0:1] = [sys.executable, "-m", "fontTools.subset"]
        r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise SystemExit(f"pyftsubset failed for {out_name}:\n{r.stderr}")
    size = out.stat().st_size
    print(f"  {out_name:38s} {size / 1024:7.1f} KB  ({len(text)} chars)")
    return size


NOTICES = """# Font notices — nomore

All web fonts in this folder are subsets of fonts released under the
**SIL Open Font License, Version 1.1** (see `OFL.txt`). They are self-hosted
as WOFF2 files and split by `unicode-range` so each language page downloads
only the glyph ranges it uses.

| File | Original font | Copyright notice | Source |
|---|---|---|---|
| `BodoniModa-latin-v3.woff2` | Bodoni Moda (variable wght 400–900, optical size pinned to opsz 11) | Copyright 2020 The Bodoni Moda Project Authors (https://github.com/indestructible-type/Bodoni) | local `BodoniModa-VF.ttf` |
| `NotoSerifKR-Regular-*.woff2` | Noto Serif CJK KR Regular (served as **Noto Serif KR**, 400) | © 2017-2024 Adobe (http://www.adobe.com/) | local `NotoSerifCJKkr-Regular.ttf` |
| `NotoSerifKR-Medium-*.woff2` | Noto Serif KR Medium (500) | © 2017-2024 Adobe (http://www.adobe.com/); Copyright 2012 Google Inc. | Google Fonts static Medium (`NotoSerifKR-Medium.ttf`) |
| `NotoSerifJP-Regular-v3.woff2` | Noto Serif CJK KR (Japanese kana/kanji fallback subset, served as `Noto Serif JP`) | © 2017-2024 Adobe (http://www.adobe.com/) | local `NotoSerifCJKkr-Regular.ttf` |
| `Pretendard-Regular-*.woff2`, `Pretendard-Medium-*.woff2` | Pretendard Regular / Medium | Copyright © 2023 Kil Hyung-jin (https://github.com/orioncactus/pretendard) | local `Pretendard-*.otf` |

Subsetting was done with `fonttools` / `pyftsubset` (see `tools/build_fonts.py`); no outlines were otherwise modified.
Bodoni Moda's `opsz` axis was pinned to 11 (the default Regular instance) to match the approved mockup's display weight; CSS also sets `font-optical-sizing:none`.
"""


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for name in STALE_FILES:
        stale = OUT_DIR / name
        if stale.exists():
            stale.unlink()

    chars = collect_site_chars()
    latin = "".join(sorted(c for c in chars if in_ranges(ord(c), LATIN_RANGES)))
    korean = "".join(sorted(c for c in chars if in_ranges(ord(c), KOREAN_RANGES)))
    cjk = "".join(sorted(c for c in chars if in_ranges(ord(c), CJK_RANGES)))

    usage = load_usage()
    if usage:
        def bucket(name: str) -> set[str]:
            return set(usage.get(name, ""))

        med500 = bucket("serif_500") | bucket("display_500")
        medium_korean = "".join(sorted(c for c in med500 if in_ranges(ord(c), KOREAN_RANGES)))
        sans400 = bucket("sans_400")
        sans500 = bucket("sans_500")
        extra = set(chr(i) for i in range(0x20, 0x7F)) | set(EXTRA_PUNCT)
        sans400_latin = "".join(sorted(c for c in (sans400 | extra) if in_ranges(ord(c), LATIN_RANGES)))
        sans400_korean = "".join(sorted(c for c in sans400 if in_ranges(ord(c), KOREAN_RANGES)))
        sans500_latin = "".join(sorted(c for c in (sans500 | extra) if in_ranges(ord(c), LATIN_RANGES)))
        sans500_korean = "".join(sorted(c for c in sans500 if in_ranges(ord(c), KOREAN_RANGES)))
        print("Using data/font-chars.json for Pretendard and Noto Serif KR Medium")
    else:
        print("data/font-chars.json not found — using all site chars (larger but safe)")
        medium_korean = korean
        sans400_latin = sans500_latin = latin
        sans400_korean = sans500_korean = korean

    print(f"Characters: latin={len(latin)} korean={len(korean)} cjk={len(cjk)} "
          f"medium_korean={len(medium_korean)}")

    medium_src = ensure_medium()
    total = 0
    with tempfile.TemporaryDirectory() as td:
        bodoni_src = instantiate_bodoni_opsz11(Path(td))
        total += run_subset(bodoni_src, latin, "BodoniModa-latin-v3.woff2", layout_features="*")

    total += run_subset(SOURCES["noto_regular"], latin, "NotoSerifKR-Regular-latin.woff2", layout_features="kern,liga")
    total += run_subset(SOURCES["noto_regular"], korean, "NotoSerifKR-Regular-korean-v3.woff2", layout_features="")
    total += run_subset(medium_src, latin, "NotoSerifKR-Medium-latin.woff2", layout_features="kern,liga")
    total += run_subset(medium_src, medium_korean, "NotoSerifKR-Medium-korean-v3.woff2", layout_features="")
    total += run_subset(SOURCES["noto_cjk"], cjk, "NotoSerifJP-Regular-v3.woff2", layout_features="")

    total += run_subset(SOURCES["pretendard_regular"], sans400_latin, "Pretendard-Regular-latin.woff2", layout_features="kern,liga")
    total += run_subset(SOURCES["pretendard_regular"], sans400_korean, "Pretendard-Regular-korean-v2.woff2", layout_features="")
    total += run_subset(SOURCES["pretendard_medium"], sans500_latin, "Pretendard-Medium-latin.woff2", layout_features="kern,liga")
    total += run_subset(SOURCES["pretendard_medium"], sans500_korean, "Pretendard-Medium-korean-v3.woff2", layout_features="")

    ofl = Path("/usr/share/common-licenses/OFL-1.1")
    if ofl.exists():
        shutil.copy2(ofl, OUT_DIR / "OFL.txt")
    else:
        (OUT_DIR / "OFL.txt").write_text(
            "SIL Open Font License 1.1 — https://openfontlicense.org\n", encoding="utf-8"
        )
    (OUT_DIR / "NOTICES.md").write_text(NOTICES, encoding="utf-8")
    print(f"Total WOFF2: {total / 1024:.1f} KB")
    print(f"Wrote fonts + OFL.txt + NOTICES.md to {OUT_DIR}")


if __name__ == "__main__":
    main()
