#!/usr/bin/env python3
"""rev4 focused verification for the nomore site — official stencil wordmark.

Serves ./dist and drives it with Playwright (Chromium) at 390x844 (mobile) and
1440x900 (PC), light AND dark colour scheme, device_scale_factor=2 (retina):
  - screenshots: hero / solid header / mobile menu / footer (+ logo crops)
  - logo-mark geometry, aspect ratio, computed mask-image / background
  - mask PNG loaded from /images/nomore-wordmark.png (HTTP 200)
  - accessibility text (h1, sr-only nomore), overflow, console errors
Writes screenshots + report to work/nomore-site/preview-logo/.
"""
from __future__ import annotations

import functools
import http.server
import json
import os
import socketserver
import threading
from pathlib import Path

_LIBS = Path("/workspace/work-tmp/debs/root/usr/lib/x86_64-linux-gnu")
if _LIBS.exists():
    _old = os.environ.get("LD_LIBRARY_PATH", "")
    os.environ["LD_LIBRARY_PATH"] = str(_LIBS) + ((":" + _old) if _old else "")

from playwright.sync_api import sync_playwright

from html.parser import HTMLParser
import re


class _VisibleText(HTMLParser):
    """Collect text nodes outside <script>/<style>; attributes (href/src/URL) are never text."""
    def __init__(self):
        super().__init__()
        self.parts = []
        self._skip = 0

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style"):
            self._skip += 1

    def handle_endtag(self, tag):
        if tag in ("script", "style") and self._skip:
            self._skip -= 1

    def handle_data(self, data):
        if not self._skip:
            self.parts.append(data)


def check_stayfolio_case(report):
    """Visible roman text must spell the brand STAYFOLIO (all caps); URLs/attributes excluded."""
    res = {}
    pages = ["index.html", "en/index.html", "ja/index.html", "404.html"]
    for rel in pages:
        p = DIST / rel
        parser = _VisibleText()
        parser.feed(p.read_text(encoding="utf-8"))
        text = " ".join(parser.parts)
        hits = re.findall(r"(?i)stayfolio[a-z]*", text)
        res[rel] = {
            "all_caps_count": hits.count("STAYFOLIO"),
            "mixed_case_hits": [h for h in hits if h != "STAYFOLIO"],
        }
    llms = (DIST / "llms.txt").read_text(encoding="utf-8")
    llms_text = re.sub(r"https?://\S+", "", llms)
    hits = re.findall(r"(?i)stayfolio[a-z]*", llms_text)
    res["llms.txt"] = {
        "all_caps_count": hits.count("STAYFOLIO"),
        "mixed_case_hits": [h for h in hits if h != "STAYFOLIO"],
    }
    return res

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"
OUT = ROOT / "preview-logo"
DATA = json.loads((ROOT / "data" / "site.json").read_text(encoding="utf-8"))
ROUTES = DATA["site"]["routes"]
LOCALES = {"ko": "ko-KR", "en": "en-US", "ja": "ja-JP"}

WALK_URLS = [
    "https://www.designtrip.kr/dt-post/?bmode=view&idx=177088681",
    "https://www.designtrip.kr/dt-post/?bmode=view&idx=177088695",
    "https://www.designtrip.kr/dt-post/?bmode=view&idx=177088697",
    "https://www.designtrip.kr/dt-post/?bmode=view&idx=177126519",
    "https://www.designtrip.kr/dt-manas",
    "https://www.designtrip.kr/dt-post/?bmode=view&idx=177088480",
    "https://www.designtrip.kr/dt-post/?bmode=view&idx=177088485",
    "https://www.designtrip.kr/dt-post/?bmode=view&idx=177088277",
]

WALK_PROBE = """() => {
  const items = Array.from(document.querySelectorAll('.walk-item'));
  const rows = items.map(li => {
    const r = li.getBoundingClientRect();
    return {x: Math.round(r.x), y: Math.round(r.y + window.scrollY), w: Math.round(r.width), h: Math.round(r.height)};
  });
  return {
    count: items.length,
    names: items.map(li => (li.querySelector('.w-name') || {}).textContent || ''),
    hrefs: items.map(li => (li.querySelector('a') || {}).getAttribute ? li.querySelector('a').getAttribute('href') : null),
    linkText: items.map(li => ((li.querySelector('a') || {}).textContent || '').trim()),
    cols: getComputedStyle(document.querySelector('.walk-list')).gridTemplateColumns,
    rows,
    intro: (document.querySelector('.walk-head p') || {}).textContent || '',
    scrollW: document.documentElement.scrollWidth, innerW: window.innerWidth,
  };
}"""


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    extensions_map = {
        **http.server.SimpleHTTPRequestHandler.extensions_map,
        ".woff2": "font/woff2",
        ".webmanifest": "application/manifest+json",
        ".svg": "image/svg+xml",
    }

    def log_message(self, *args):
        pass


def start_server():
    handler = functools.partial(QuietHandler, directory=str(DIST))
    httpd = socketserver.ThreadingTCPServer(("127.0.0.1", 0), handler)
    httpd.daemon_threads = True
    port = httpd.server_address[1]
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd, f"http://127.0.0.1:{port}"


def attach(page):
    errors = []
    bad = []
    page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("requestfailed", lambda r: errors.append("requestfailed " + r.url))
    page.on("response", lambda r: bad.append({"url": r.url.split("?")[0], "status": r.status}) if r.status >= 400 else None)
    return page, errors, bad


LOGO_PROBE = """() => {
  const out = {};
  const pick = (key, el) => {
    if (!el) { out[key] = null; return; }
    const r = el.getBoundingClientRect();
    const cs = getComputedStyle(el);
    out[key] = {
      w: +r.width.toFixed(2), h: +r.height.toFixed(2),
      ratio: +(r.width / r.height).toFixed(3),
      color: cs.backgroundColor, opacity: cs.opacity,
      mask: cs.maskImage || cs.webkitMaskImage || 'none',
      filter: cs.filter,
      visible: cs.display !== 'none' && cs.visibility !== 'hidden'
    };
  };
  pick('header', document.querySelector('.site-header .wordmark .logo-mark'));
  pick('mmHead', document.querySelector('.mm-head .wordmark .logo-mark'));
  pick('hero', document.querySelector('.hero-wordmark .logo-mark'));
  pick('footer', document.querySelector('.footer-wordmark .logo-mark'));
  const hdr = document.querySelector('#site-header') || document.querySelector('.site-header');
  out.headerSolid = hdr ? hdr.classList.contains('is-solid') : null;
  out.headerColor = hdr ? getComputedStyle(hdr).color : null;
  out.h1Count = document.querySelectorAll('h1').length;
  out.h1Text = document.querySelector('h1') ? document.querySelector('h1').textContent.trim() : null;
  out.visibleWordmarkText = Array.from(document.querySelectorAll('.wordmark, .hero-wordmark, .footer-wordmark')).map(e => {
    const clone = e.cloneNode(true);
    clone.querySelectorAll('.sr-only').forEach(n => n.remove());
    return clone.textContent.trim();
  });
  out.scrollWidth = document.documentElement.scrollWidth;
  out.innerWidth = window.innerWidth;
  const logos = performance.getEntriesByType('resource').filter(r => r.name.includes('nomore-wordmark'));
  out.logoResource = logos.map(r => ({name: r.name.split('/').pop(), transferSize: r.transferSize, duration: Math.round(r.duration)}));
  out.cssHref = (document.querySelector('link[rel=stylesheet]') || {}).href || '';
  return out;
}"""


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for old in list(OUT.glob("*.jpg")) + list(OUT.glob("*.png")):
        old.unlink()
    httpd, base = start_server()
    report = {"checks": {}, "screenshots": []}

    def shot(page, name, kind="jpeg", clip=None):
        p = OUT / (name + (".jpg" if kind == "jpeg" else ".png"))
        if kind == "jpeg":
            page.screenshot(path=str(p), type="jpeg", quality=88, clip=clip)
        else:
            page.screenshot(path=str(p), type="png", clip=clip)
        report["screenshots"].append(str(p.relative_to(ROOT)))
        return p

    def el_shot(page, selector, name):
        p = OUT / (name + ".jpg")
        page.locator(selector).screenshot(path=str(p), type="jpeg", quality=88)
        report["screenshots"].append(str(p.relative_to(ROOT)))
        return p

    def scroll_to(page, selector, pad=78):
        page.evaluate(
            """([sel, pad]) => {
              document.documentElement.style.scrollBehavior='auto';
              const el = document.querySelector(sel);
              if (!el) return;
              const r = el.getBoundingClientRect();
              window.scrollTo(0, Math.max(0, r.top + window.scrollY - pad));
            }""",
            [selector, pad],
        )
        page.wait_for_timeout(450)

    def to_bottom(page):
        page.evaluate("document.documentElement.style.scrollBehavior='auto'; window.scrollTo(0, document.documentElement.scrollHeight)")
        page.wait_for_timeout(450)

    def to_top(page):
        page.evaluate("document.documentElement.style.scrollBehavior='auto'; window.scrollTo(0, 0)")
        page.wait_for_timeout(350)

    def clip_of(page, selector, pad=6):
        r = page.evaluate(
            """(sel) => { const el = document.querySelector(sel); if (!el) return null;
               const r = el.getBoundingClientRect(); return {x:r.x,y:r.y,w:r.width,h:r.height}; }""",
            selector,
        )
        if not r:
            return None
        return {"x": max(0, r["x"] - pad), "y": max(0, r["y"] - pad), "width": r["w"] + pad * 2, "height": r["h"] + pad * 2}

    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(args=["--no-sandbox"])

            # Full matrix: ko light/dark × mobile/desktop
            for theme in ("light", "dark"):
                for mode, vp in (("m", {"width": 390, "height": 844}), ("d", {"width": 1440, "height": 900})):
                    ctx = browser.new_context(
                        viewport=vp, locale=LOCALES["ko"], color_scheme=theme,
                        device_scale_factor=2, is_mobile=(mode == "m"), has_touch=(mode == "m"),
                    )
                    page, errors, bad = attach(ctx.new_page())
                    page.goto(base + ROUTES["ko"], wait_until="networkidle", timeout=30000)
                    page.wait_for_timeout(600)
                    page.evaluate("() => document.fonts.ready")
                    page.wait_for_timeout(300)

                    key = f"{mode}-ko-{theme}"
                    chk = {}
                    chk["hero_state"] = page.evaluate(LOGO_PROBE)
                    shot(page, f"{mode}-ko-{theme}-01-hero")

                    # logo crop at retina (png, no quality loss)
                    hero_clip = clip_of(page, ".hero-wordmark", pad=10)
                    if hero_clip:
                        shot(page, f"{mode}-ko-{theme}-01-hero-logo-2x", "png", hero_clip)
                    hdr_clip = clip_of(page, ".site-header .wordmark", pad=8)
                    if hdr_clip:
                        shot(page, f"{mode}-ko-{theme}-01-header-logo-2x", "png", hdr_clip)

                    # solid header after scroll
                    scroll_to(page, "#story")
                    chk["solid_state"] = page.evaluate(LOGO_PROBE)
                    shot(page, f"{mode}-ko-{theme}-02-header-solid")
                    hdr_clip2 = clip_of(page, ".site-header .wordmark", pad=8)
                    if hdr_clip2:
                        shot(page, f"{mode}-ko-{theme}-02-header-solid-logo-2x", "png", hdr_clip2)

                    # mobile menu
                    if mode == "m":
                        to_top(page)
                        page.locator("#menu-btn").click()
                        page.wait_for_timeout(600)
                        chk["menu_open"] = page.evaluate("() => { const m = document.querySelector('#mobile-menu'); return {hidden: m.hidden, open: m.classList.contains('is-open')}; }")
                        chk["menu_state"] = page.evaluate(LOGO_PROBE)
                        shot(page, f"{mode}-ko-{theme}-03-menu")
                        mm_clip = clip_of(page, ".mm-head .wordmark", pad=8)
                        if mm_clip:
                            shot(page, f"{mode}-ko-{theme}-03-menu-logo-2x", "png", mm_clip)
                        page.locator("#mm-close").click()
                        page.wait_for_timeout(400)

                    # footer
                    to_bottom(page)
                    chk["footer_state"] = page.evaluate(LOGO_PROBE)
                    shot(page, f"{mode}-ko-{theme}-04-footer")
                    f_clip = clip_of(page, ".footer-wordmark", pad=10)
                    if f_clip:
                        shot(page, f"{mode}-ko-{theme}-04-footer-logo-2x", "png", f_clip)

                    # walk notes (8 places, DESIGNTRIP links)
                    scroll_to(page, ".walk", pad=70)
                    chk["walk"] = page.evaluate(WALK_PROBE)
                    shot(page, f"{mode}-ko-{theme}-05-walk")
                    scroll_to(page, ".address-note", pad=80)
                    shot(page, f"{mode}-ko-{theme}-06-walk-end")
                    el_shot(page, ".walk", f"{mode}-ko-{theme}-05-walk-full")

                    # 04 REVIEWS section header + nav labels
                    scroll_to(page, "#voices .sec-head", pad=70)
                    page.wait_for_timeout(350)
                    chk["labels"] = page.evaluate(
                        """() => ({
                          nav: Array.from(document.querySelectorAll('#primary-nav a')).map(a => a.textContent.trim()),
                          mm: Array.from(document.querySelectorAll('#mm-nav .mm-en')).map(a => a.textContent.trim()),
                          sec04: (document.querySelector('#voices .sec-label') || {}).textContent || '',
                          menuBtnText: '',
                        })"""
                    )
                    shot(page, f"{mode}-ko-{theme}-07-reviews")

                    chk["console_errors"] = errors
                    chk["bad_responses"] = bad
                    report["checks"][key] = chk
                    ctx.close()

            # EN / JA samples
            for lang, theme, mode, vp in (
                ("en", "dark", "d", {"width": 1440, "height": 900}),
                ("en", "light", "m", {"width": 390, "height": 844}),
                ("ja", "light", "d", {"width": 1440, "height": 900}),
                ("ja", "dark", "m", {"width": 390, "height": 844}),
            ):
                ctx = browser.new_context(
                    viewport=vp, locale=LOCALES[lang], color_scheme=theme,
                    device_scale_factor=2, is_mobile=(mode == "m"), has_touch=(mode == "m"),
                )
                page, errors, bad = attach(ctx.new_page())
                page.goto(base + ROUTES[lang], wait_until="networkidle", timeout=30000)
                page.wait_for_timeout(600)
                page.evaluate("() => document.fonts.ready")
                key = f"{mode}-{lang}-{theme}"
                chk = {"hero_state": page.evaluate(LOGO_PROBE)}
                shot(page, f"{mode}-{lang}-{theme}-01-hero")
                scroll_to(page, ".walk", pad=70)
                chk["walk"] = page.evaluate(WALK_PROBE)
                shot(page, f"{mode}-{lang}-{theme}-05-walk")
                el_shot(page, ".walk", f"{mode}-{lang}-{theme}-05-walk-full")
                to_bottom(page)
                chk["footer_state"] = page.evaluate(LOGO_PROBE)
                shot(page, f"{mode}-{lang}-{theme}-04-footer")
                chk["console_errors"] = errors
                chk["bad_responses"] = bad
                report["checks"][key] = chk
                ctx.close()

            # 404 page logo check
            ctx = browser.new_context(viewport={"width": 1440, "height": 900}, color_scheme="light", device_scale_factor=1)
            page, errors, bad = attach(ctx.new_page())
            page.goto(base + "/404.html", wait_until="networkidle", timeout=30000)
            page.wait_for_timeout(450)
            report["checks"]["404"] = {
                "logo": page.evaluate(LOGO_PROBE),
                "console_errors": errors,
                "bad_responses": bad,
            }
            shot(page, "d-light-404")
            ctx.close()

            browser.close()
    finally:
        httpd.shutdown()

    # --- assertions ---------------------------------------------------------
    issues = []
    EXPECT_RATIO = 368 / 44
    for key, chk in report["checks"].items():
        if key == "404":
            logos = [chk["logo"]["header"]]
        else:
            hs = chk.get("hero_state") or {}
            logos = [x for x in (hs.get("header"), hs.get("hero"), hs.get("footer")) if x]
            if "menu_state" in chk:
                logos.append(chk["menu_state"].get("mmHead"))
            if "solid_state" in chk:
                logos.append(chk["solid_state"].get("header"))
            if "footer_state" in chk:
                logos.append(chk["footer_state"].get("footer"))
            if hs.get("h1Count") != 1 or hs.get("h1Text") != "nomore":
                issues.append(f"{key}: h1 {hs.get('h1Count')} / {hs.get('h1Text')!r}")
            if any(t for t in hs.get("visibleWordmarkText", [])):
                issues.append(f"{key}: visible wordmark text left {hs.get('visibleWordmarkText')}")
            if hs.get("scrollWidth", 0) > hs.get("innerWidth", 1):
                issues.append(f"{key}: horizontal overflow {hs.get('scrollWidth')} > {hs.get('innerWidth')}")
            res = hs.get("logoResource") or []
            if not res or not any(r["name"] == "nomore-wordmark.png" for r in res):
                issues.append(f"{key}: nomore-wordmark.png not fetched {res}")
        for name, l in enumerate(logos):
            if l is None:
                issues.append(f"{key}: missing logo #{name}")
                continue
            if "nomore-wordmark.png" not in (l.get("mask") or ""):
                issues.append(f"{key}: mask not applied #{name} {l.get('mask')}")
            if l["w"] <= 0 or l["h"] <= 0:
                issues.append(f"{key}: zero logo box #{name}")
            if abs(l["ratio"] - EXPECT_RATIO) > 0.05:
                issues.append(f"{key}: logo ratio off #{name} {l['ratio']}")
        if chk.get("console_errors"):
            issues.append(f"{key}: console errors {chk['console_errors']}")
        if chk.get("bad_responses"):
            issues.append(f"{key}: bad responses {chk['bad_responses']}")
        if "menu_open" in chk and (chk["menu_open"].get("hidden") or not chk["menu_open"].get("open")):
            issues.append(f"{key}: mobile menu did not open {chk['menu_open']}")
        if "solid_state" in chk and not chk["solid_state"].get("headerSolid"):
            issues.append(f"{key}: header not solid after scroll")
        w = chk.get("walk")
        if w:
            if w["count"] != 8:
                issues.append(f"{key}: walk count {w['count']}")
            if w["hrefs"] != WALK_URLS:
                issues.append(f"{key}: walk hrefs mismatch {w['hrefs']}")
            if w["scrollW"] > w["innerW"]:
                issues.append(f"{key}: walk overflow {w['scrollW']}>{w['innerW']}")
            if key.startswith("d-"):
                xs = sorted(set(r["x"] for r in w["rows"]))
                ys = sorted(set(r["y"] for r in w["rows"]))
                if len(xs) != 2 or len(ys) != 4:
                    issues.append(f"{key}: walk grid not 2x4 xs={xs} ys={ys}")
            elif key.startswith("m-"):
                ys = sorted(set(r["y"] for r in w["rows"]))
                if len(ys) != 8:
                    issues.append(f"{key}: mobile walk not single column ({len(ys)} rows)")
        lb = chk.get("labels")
        if lb:
            if lb["nav"] and lb["nav"][3] != "REVIEWS":
                issues.append(f"{key}: nav label not REVIEWS {lb['nav']}")
            if lb["mm"] and lb["mm"][3] != "REVIEWS":
                issues.append(f"{key}: mobile menu label not REVIEWS {lb['mm']}")
            if lb["sec04"] != "REVIEWS":
                issues.append(f"{key}: section 04 label not REVIEWS {lb['sec04']!r}")

    report["issues"] = issues
    report["stayfolio_case"] = check_stayfolio_case(report)
    for rel, r in report["stayfolio_case"].items():
        if r["mixed_case_hits"]:
            issues.append(f"stayfolio case: {rel} -> {r['mixed_case_hits']}")
    report["ok"] = not issues
    (OUT / "qa-logo-report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"ok": report["ok"], "issues": issues[:20], "issue_count": len(issues),
                      "screenshots": len(report["screenshots"])}, ensure_ascii=False, indent=2))
    # compact geometry summary
    for k in ("m-ko-light", "m-ko-dark", "d-ko-light", "d-ko-dark"):
        c = report["checks"].get(k, {})
        hs = c.get("hero_state", {})
        def g(x):
            return f"{x['w']}x{x['h']}" if x else "-"
        print(k, "hero", g(hs.get("hero")), "header(top)", g(hs.get("header")), "heroColor", hs.get("hero", {}).get("color"),
              "| solid", g(c.get("solid_state", {}).get("header")), "color", c.get("solid_state", {}).get("header", {}).get("color"),
              "| footer", g(c.get("footer_state", {}).get("footer")), "color", c.get("footer_state", {}).get("footer", {}).get("color"))


if __name__ == "__main__":
    main()
