#!/usr/bin/env python3
"""Record which characters are actually rendered by each font stack/weight.

Serves ../dist, walks every text node with Playwright and groups characters by
computed font family (Pretendard / Bodoni Moda / serif) and weight (400/500),
for ko, en, ja and 404.html. Saves data/font-chars.json.

tools/build_fonts.py uses this file to keep Pretendard and the Noto Serif KR
Medium / Noto Serif JP Medium subsets small (only characters really used).
Re-run after copy changes, then rebuild fonts and the site:

    python3 build.py
    python3 scripts/collect_font_chars.py
    python3 tools/build_fonts.py
    python3 build.py
"""
from __future__ import annotations

import datetime
import functools
import http.server
import json
import os
import re
import socketserver
import threading
from pathlib import Path

_LIBS = Path("/workspace/work-tmp/debs/root/usr/lib/x86_64-linux-gnu")
if _LIBS.exists():
    _old = os.environ.get("LD_LIBRARY_PATH", "")
    os.environ["LD_LIBRARY_PATH"] = str(_LIBS) + ((":" + _old) if _old else "")

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"
OUT = ROOT / "data" / "font-chars.json"


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    extensions_map = {
        **http.server.SimpleHTTPRequestHandler.extensions_map,
        ".woff2": "font/woff2",
        ".webmanifest": "application/manifest+json",
        ".svg": "image/svg+xml",
    }

    def log_message(self, *args):
        pass


COLLECT_JS = r"""() => {
  const out = {
    sans_400: new Set(), sans_500: new Set(),
    serif_400: new Set(), serif_500: new Set(),
    display_400: new Set(), display_500: new Set()
  };
  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  let n;
  while ((n = walker.nextNode())) {
    const t = n.nodeValue || '';
    if (!t.trim()) continue;
    const el = n.parentElement;
    if (!el) continue;
    const tag = el.tagName;
    if (tag === 'SCRIPT' || tag === 'STYLE' || tag === 'NOSCRIPT') continue;
    const cs = getComputedStyle(el);
    const fam = cs.fontFamily || '';
    const wgt = parseInt(cs.fontWeight, 10) >= 500 ? '500' : '400';
    let kind;
    if (/Pretendard/.test(fam)) kind = 'sans';
    else if (/Bodoni Moda/.test(fam)) kind = 'display';
    else kind = 'serif';
    const bucket = out[kind + '_' + wgt];
    for (const ch of t) bucket.add(ch);
  }
  // Lightbox captions are injected by JS from data-lb-cap (styled sans 400)
  document.querySelectorAll('[data-lb-cap]').forEach(el => {
    for (const ch of (el.getAttribute('data-lb-cap') || '')) out.sans_400.add(ch);
  });
  // CSS ::before quote mark
  if (document.querySelector('.quote blockquote')) out.display_400.add('\u201C');
  const res = {};
  for (const k in out) res[k] = Array.from(out[k]).sort().join('');
  return res;
}"""


def main() -> None:
    handler = functools.partial(QuietHandler, directory=str(DIST))
    httpd = socketserver.ThreadingTCPServer(("127.0.0.1", 0), handler)
    httpd.daemon_threads = True
    port = httpd.server_address[1]
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{port}"
    pages = [("ko", "/"), ("en", "/en/"), ("ja", "/ja/"), ("404", "/404.html")]

    buckets = {k: set() for k in ("sans_400", "sans_500", "serif_400", "serif_500", "display_400", "display_500")}
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(args=["--no-sandbox"])
            for name, route in pages:
                ctx = browser.new_context(viewport={"width": 1440, "height": 900}, locale="ko-KR")
                page = ctx.new_page()
                page.goto(base + route, wait_until="networkidle", timeout=30000)
                page.wait_for_timeout(400)
                data = page.evaluate(COLLECT_JS)
                for k, v in data.items():
                    buckets[k] |= set(v)
                ctx.close()
            browser.close()
    finally:
        httpd.shutdown()

    payload = {
        "generated_at": datetime.datetime.now().isoformat(timespec="seconds"),
        "note": "Characters rendered per computed font stack/weight (ko, en, ja, 404). Used by tools/build_fonts.py.",
        "buckets": {k: "".join(sorted(v)) for k, v in buckets.items()},
    }
    OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    for k, v in payload["buckets"].items():
        print(f"  {k:12s} {len(v)} chars")
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
