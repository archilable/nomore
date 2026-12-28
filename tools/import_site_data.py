#!/usr/bin/env python3
"""One-time importer: work/mini-apps/nomore-web/site-data.js -> data/site.json.

The approved Pickle mini-app stores its content in a plain JavaScript object
(`window.NOMORE_SITE = {...}`).  This script converts that object literal into
JSON (single source of truth for the static build) and adds the small amount
of site-level configuration the real website needs (domain, routes, OG images,
404 copy).

Run from anywhere:
    python3 work/nomore-site/tools/import_site_data.py
"""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORKSPACE = ROOT.parents[1]
SRC = WORKSPACE / "work" / "mini-apps" / "nomore-web" / "site-data.js"
OUT = ROOT / "data" / "site.json"


class JsLiteralParser:
    """Parser for the JSON-like subset used by site-data.js."""

    def __init__(self, text: str):
        self.s = text
        self.i = 0
        self.n = len(text)

    def ws(self) -> None:
        while self.i < self.n and self.s[self.i] in " \t\r\n":
            self.i += 1

    def peek(self) -> str:
        self.ws()
        return self.s[self.i] if self.i < self.n else ""

    def parse(self):
        value = self.value()
        self.ws()
        if self.i != self.n:
            raise ValueError(f"trailing input at {self.i}: {self.s[self.i:self.i+40]!r}")
        return value

    def value(self):
        c = self.peek()
        if c == "{":
            return self.obj()
        if c == "[":
            return self.arr()
        if c in "'\"":
            return self.string()
        m = re.match(r"-?\d+(?:\.\d+)?|true|false|null", self.s[self.i:])
        if m:
            tok = m.group(0)
            self.i += len(tok)
            if tok == "true":
                return True
            if tok == "false":
                return False
            if tok == "null":
                return None
            return float(tok) if "." in tok else int(tok)
        raise ValueError(f"unexpected {c!r} at {self.i}")

    def string(self) -> str:
        q = self.s[self.i]
        self.i += 1
        out = []
        while self.i < self.n:
            c = self.s[self.i]
            if c == "\\":
                self.i += 1
                e = self.s[self.i]
                if e == "n":
                    out.append("\n")
                elif e == "t":
                    out.append("\t")
                elif e == "r":
                    out.append("\r")
                elif e == "u":
                    out.append(chr(int(self.s[self.i + 1:self.i + 5], 16)))
                    self.i += 4
                else:
                    out.append(e)
                self.i += 1
            elif c == q:
                self.i += 1
                return "".join(out)
            else:
                out.append(c)
                self.i += 1
        raise ValueError("unterminated string")

    def key(self) -> str:
        c = self.peek()
        if c in "'\"":
            return self.string()
        m = re.match(r"[A-Za-z_$][A-Za-z0-9_$]*", self.s[self.i:])
        if not m:
            raise ValueError(f"bad key at {self.i}")
        k = m.group(0)
        self.i += len(k)
        return k

    def obj(self) -> dict:
        assert self.s[self.i] == "{"
        self.i += 1
        d = {}
        while True:
            c = self.peek()
            if c == "}":
                self.i += 1
                return d
            k = self.key()
            self.ws()
            assert self.s[self.i] == ":"
            self.i += 1
            d[k] = self.value()
            self.ws()
            if self.s[self.i] == ",":
                self.i += 1
            elif self.s[self.i] == "}":
                pass
            else:
                raise ValueError(f"expected , or }} at {self.i}")

    def arr(self) -> list:
        assert self.s[self.i] == "["
        self.i += 1
        a = []
        while True:
            c = self.peek()
            if c == "]":
                self.i += 1
                return a
            a.append(self.value())
            self.ws()
            if self.s[self.i] == ",":
                self.i += 1
            elif self.s[self.i] == "]":
                pass
            else:
                raise ValueError(f"expected , or ] at {self.i}")


def load_js_literal(path: Path) -> dict:
    src = path.read_text(encoding="utf-8")
    src = re.sub(r"/\*.*?\*/", "", src, flags=re.S)
    start = src.index("{")
    end = src.rindex("}") + 1
    return JsLiteralParser(src[start:end]).parse()


def main() -> None:
    data = load_js_literal(SRC)

    # --- site-level configuration for the real static build -----------------
    data["site"] = {
        "domain": "https://nomore.archilable.com",
        "defaultLang": "ko",
        "languages": ["ko", "en", "ja"],
        "routes": {"ko": "/", "en": "/en/", "ja": "/ja/"},
        "langLabels": {"ko": "KR", "en": "EN", "ja": "JP"},
        "ogLocales": {"ko": "ko_KR", "en": "en_US", "ja": "ja_JP"},
        "ogImage": {
            "ko": "images/og/nomore-og-ko.jpg",
            "en": "images/og/nomore-og-en.jpg",
            "ja": "images/og/nomore-og-ja.jpg",
        },
        "ogImageWidth": 1200,
        "ogImageHeight": 630,
        "ogImageAlt": {
            "ko": "노을 지는 루프탑 위에 얹은 nomore 워드마크와 nothing is more",
            "en": "nomore wordmark over the rooftop at dusk, with nothing is more",
            "ja": "夕暮れのルーフトップに重ねたnomoreワードマークとnothing is more",
        },
        "priceRange": "₩200,000 – ₩280,000",
        "telephone": "+82-10-2936-0677",
        "address": {
            "ko": {"addressRegion": "서울특별시", "addressLocality": "서대문구 연희동"},
            "en": {"addressRegion": "Seoul", "addressLocality": "Yeonhui-dong, Seodaemun-gu"},
            "ja": {"addressRegion": "ソウル特別市", "addressLocality": "西大門区 延禧洞"},
        },
        "addressCountry": "KR",
        "preloadFonts": {
            "ko": "NotoSerifKR-Regular-korean.woff2",
            "en": "NotoSerifKR-Regular-latin.woff2",
            "ja": "NotoSerifJP-Regular.woff2",
        },
    }

    data["notFound"] = {
        "title": "404 — nomore",
        "description": "페이지를 찾을 수 없습니다 — nomore",
        "eyebrow": "404",
        "heading": {
            "ko": "페이지를 찾을 수 없습니다.",
            "en": "Page not found.",
            "ja": "ページが見つかりません。",
        },
        "body": {
            "ko": "주소가 바뀌었거나 없는 페이지입니다. 아래에서 원하는 언어로 이어가세요.",
            "en": "The page has moved or does not exist. Continue in your language below.",
            "ja": "ページが移動したか、存在しません。下から言語を選んで続けてください。",
        },
        "home": {
            "ko": "한국어 홈으로",
            "en": "English home",
            "ja": "日本語ホーム",
        },
    }

    # small accessibility layer used by the static header
    data["i18n"]["ko"]["ui"]["language"] = "언어"
    data["i18n"]["en"]["ui"]["language"] = "Language"
    data["i18n"]["ja"]["ui"]["language"] = "言語"

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {OUT} ({OUT.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
