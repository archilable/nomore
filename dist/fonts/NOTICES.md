# Font notices — nomore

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
