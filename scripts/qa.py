#!/usr/bin/env python3
"""Verification suite for the static nomore site.

Serves ./dist on a local http.server and drives it with Playwright (Chromium):
  - screenshots at 390x844 and 1440x900 for ko / en / ja (+ dark mode)
  - overflow, console errors, failed requests, broken images
  - click-through checks: tabs, lightbox, menu, accordion, anchors, language links
  - fonts: woff2 network 200 + FontFace status + computed family
  - no-JS readability + HTML source grep checks
  - SEO/GEO/config files (robots, sitemap, llms.txt, JSON-LD, OG images, icons)
  - first-load transfer sizes per language (HTML/CSS/JS/fonts/images)

Usage:
    python3 work/nomore-site/scripts/qa.py
Outputs:
    work/nomore-site/preview/*.jpg
    work/nomore-site/qa-report.json
"""
from __future__ import annotations

import functools
import http.server
import json
import os
import re
import socketserver
import threading
from pathlib import Path

# In this workspace Chromium's shared libraries live under work-tmp/debs; add
# them (plus the workspace fonts) to the environment before Playwright starts.
_LIBS = Path("/workspace/work-tmp/debs/root/usr/lib/x86_64-linux-gnu")
if _LIBS.exists():
    _old = os.environ.get("LD_LIBRARY_PATH", "")
    os.environ["LD_LIBRARY_PATH"] = str(_LIBS) + ((":" + _old) if _old else "")

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"
PREVIEW = ROOT / "preview"
REPORT_PATH = ROOT / "qa-report.json"
DATA = json.loads((ROOT / "data" / "site.json").read_text(encoding="utf-8"))

DOMAIN = DATA["site"]["domain"].rstrip("/")
ROUTES = DATA["site"]["routes"]
LANGS = DATA["site"]["languages"]
LOCALES = {"ko": "ko-KR", "en": "en-US", "ja": "ja-JP"}


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    extensions_map = {
        **http.server.SimpleHTTPRequestHandler.extensions_map,
        ".woff2": "font/woff2",
        ".webmanifest": "application/manifest+json",
        ".svg": "image/svg+xml",
        ".ico": "image/x-icon",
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
    responses = []
    page.on("console", lambda m: errors.append({"type": "console", "text": m.text}) if m.type == "error" else None)
    page.on("pageerror", lambda e: errors.append({"type": "pageerror", "text": str(e)}))
    page.on("requestfailed", lambda r: errors.append({"type": "requestfailed", "url": r.url, "failure": r.failure}))
    page.on("response", lambda r: responses.append({"url": r.url, "status": r.status, "ct": r.headers.get("content-type", "")}))
    return page, errors, responses


def goto(page, url):
    page.goto(url, wait_until="networkidle", timeout=30000)
    page.wait_for_timeout(650)


def shot(page, name: str) -> str:
    path = PREVIEW / name
    page.screenshot(path=str(path), type="jpeg", quality=84)
    return str(path.relative_to(ROOT))


def jump_to(page, selector: str, offset=None, above: int = 0, wait: int = 420):
    page.evaluate("document.documentElement.style.scrollBehavior='auto'")
    page.evaluate(
        """([sel, off, above]) => {
          const el = document.querySelector(sel);
          if (!el) return;
          const head = window.innerWidth >= 1024 ? 84 : 64;
          const top = el.getBoundingClientRect().top + window.scrollY - (off == null ? head + 8 : off);
          window.scrollTo(0, Math.max(0, top - (above || 0)));
        }""",
        [selector, offset, above],
    )
    page.wait_for_timeout(wait)


def preload(page):
    """Scroll through the page to trigger lazy images and reveal animations."""
    page.evaluate("document.documentElement.style.scrollBehavior='auto'")
    h = page.evaluate("document.documentElement.scrollHeight")
    vh = page.evaluate("window.innerHeight")
    y = 0
    while y < h:
        page.evaluate("(y) => window.scrollTo(0, y)", y)
        page.wait_for_timeout(110)
        y += int(vh * 0.75)
    page.evaluate("window.scrollTo(0, document.documentElement.scrollHeight)")
    page.wait_for_timeout(350)
    page.evaluate("window.scrollTo(0, 0)")
    page.wait_for_timeout(300)


def scroll_gallery(page, room_index: int):
    page.evaluate("document.documentElement.style.scrollBehavior='auto'")
    page.evaluate(
        """(i) => {
          const p = document.querySelector('.room-panel[data-room-panel="' + i + '"]');
          if (!p) return;
          const r = p.getBoundingClientRect();
          window.scrollTo(0, Math.max(0, r.top + window.scrollY - 90));
        }""",
        room_index,
    )
    page.wait_for_timeout(250)
    page.evaluate(
        """(i) => {
          const g = document.querySelector('.room-panel[data-room-panel="' + i + '"] .gallery');
          if (g) g.scrollLeft = g.scrollWidth;
        }""",
        room_index,
    )
    page.wait_for_timeout(450)
    page.evaluate(
        """(i) => {
          const g = document.querySelector('.room-panel[data-room-panel="' + i + '"] .gallery');
          if (g) g.scrollLeft = 0;
        }""",
        room_index,
    )


def load_all_room_images(page):
    """Visit both tabs and swipe each horizontal gallery so every lazy image loads."""
    tabs = page.locator("[data-room-tab]")
    n = tabs.count()
    for i in range(n):
        tabs.nth(i).click()
        page.wait_for_timeout(350)
        scroll_gallery(page, i)
    tabs.nth(0).click()
    page.wait_for_timeout(200)


def images_state(page):
    return page.evaluate(
        """() => {
          const imgs = Array.from(document.images).filter(i => i.getAttribute('src'));
          const broken = imgs.filter(i => !i.complete || i.naturalWidth === 0).map(i => i.getAttribute('src'));
          return { count: imgs.length, broken };
        }"""
    )


def body_key_strings(lang: str) -> list[str]:
    i = DATA["i18n"][lang]
    return [
        i["story"]["heading"].split("\n")[0],
        DATA["rooms"][1]["description"][lang][:36],
        i["voices"]["closing"][:30],
        i["info"]["heading"],
    ]


def check_source_grep(report: dict):
    """Verify copy is present in HTML source (curl-like, no JS)."""
    res = {}
    paths = {"ko": "index.html", "en": "en/index.html", "ja": "ja/index.html"}
    for lang in LANGS:
        html = (DIST / paths[lang]).read_text(encoding="utf-8")
        keys = body_key_strings(lang)
        missing = [k for k in keys if k not in html]
        res[lang] = {
            "path": "dist/" + paths[lang],
            "bytes": len(html.encode("utf-8")),
            "checked_strings": keys,
            "missing": missing,
            "has_prompt_link": "prompt:" in html,
            "has_data_i18n": "data-i18n" in html,
            "has_site_data_js": "site-data.js" in html,
            "html_lang": (re.search(r'<html[^>]*lang="([^"]+)"', html) or [None, None])[1],
            "title": (re.search(r"<title>(.*?)</title>", html, re.S) or [None, ""])[1],
        }
    report["source_grep"] = res


def check_static_files(report: dict):
    res = {}
    files = ["robots.txt", "sitemap.xml", "llms.txt", "404.html", "_headers", "_redirects",
             "CNAME", "favicon.ico", "favicon.svg", "apple-touch-icon.png", "site.webmanifest",
             "images/og/nomore-og-ko.jpg", "images/og/nomore-og-en.jpg", "images/og/nomore-og-ja.jpg",
             "icons/icon-192.png", "icons/icon-512.png"]
    res["missing_files"] = [f for f in files if not (DIST / f).exists()]
    res["robots_txt"] = (DIST / "robots.txt").read_text(encoding="utf-8").strip()
    res["cname"] = (DIST / "CNAME").read_text(encoding="utf-8").strip()
    res["headers_contains"] = {
        "nosniff": "X-Content-Type-Options: nosniff" in (DIST / "_headers").read_text(encoding="utf-8"),
        "images_cache": "/images/*" in (DIST / "_headers").read_text(encoding="utf-8") and "max-age=31536000" in (DIST / "_headers").read_text(encoding="utf-8"),
        "fonts_cache": "/fonts/*" in (DIST / "_headers").read_text(encoding="utf-8"),
    }
    res["redirects"] = (DIST / "_redirects").read_text(encoding="utf-8").strip().splitlines()
    res["llms_has"] = {k: k in (DIST / "llms.txt").read_text(encoding="utf-8") for k in
                       ["# nomore", "nothing is more", "Check-in 16:00", "STAYFOLIO", ROUTES["en"], ROUTES["ja"]]}
    try:
        import xml.etree.ElementTree as ET
        root = ET.fromstring((DIST / "sitemap.xml").read_text(encoding="utf-8"))
        ns = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9", "x": "http://www.w3.org/1999/xhtml"}
        urls = []
        for u in root.findall("s:url", ns):
            loc = u.findtext("s:loc", namespaces=ns)
            alts = {a.attrib.get("hreflang"): a.attrib.get("href") for a in u.findall("x:link", ns)}
            urls.append({"loc": loc, "alternates": alts})
        res["sitemap"] = {"valid_xml": True, "urls": urls}
    except Exception as exc:
        res["sitemap"] = {"valid_xml": False, "error": str(exc)}
    try:
        res["webmanifest"] = json.loads((DIST / "site.webmanifest").read_text(encoding="utf-8"))
    except Exception as exc:
        res["webmanifest_error"] = str(exc)
    # OG image dimensions + favicon readability
    try:
        from PIL import Image
        og = {}
        for lang in LANGS:
            p = DIST / DATA["site"]["ogImage"][lang]
            with Image.open(p) as im:
                og[lang] = {"size": list(im.size), "bytes": p.stat().st_size, "format": im.format}
        res["og_images"] = og
        res["apple_touch_icon_size"] = list(Image.open(DIST / "apple-touch-icon.png").size)
    except Exception as exc:
        res["image_check_error"] = str(exc)
    # 404 checks
    nf = (DIST / "404.html").read_text(encoding="utf-8")
    res["404"] = {"noindex": 'content="noindex' in nf, "has_trilingual_links": all(h in nf for h in ['href="/"', 'href="/en/"', 'href="/ja/"'])}
    report["static_files"] = res


def check_html_documents(report: dict):
    """Parse the generated HTML files (metadata, JSON-LD, links)."""
    try:
        import lxml.html
    except Exception as exc:
        report["html_documents_error"] = f"lxml unavailable: {exc}"
        return
    pages = [("ko", "index.html", ROUTES["ko"]), ("en", "en/index.html", ROUTES["en"]),
             ("ja", "ja/index.html", ROUTES["ja"]), ("404", "404.html", None)]
    ids_by_file = {}
    docs = {}
    for key, rel, route in pages:
        raw = (DIST / rel).read_text(encoding="utf-8")
        doc = lxml.html.fromstring(raw)
        docs[key] = doc
        ids_by_file[key] = {el.get("id") for el in doc.iter() if el.get("id")}

    res = {"anchors": {}, "meta": {}, "jsonld": {}}
    all_ok = True
    for key, rel, route in pages:
        doc = docs[key]
        lang = key if key in LANGS else "ko"
        anchors = []
        bad = []
        for a in doc.iter("a"):
            href = a.get("href")
            if href is None:
                bad.append({"reason": "missing href"})
                continue
            item = {"href": href, "text": " ".join((a.text_content() or "").split())[:60],
                    "target": a.get("target"), "rel": a.get("rel")}
            anchors.append(item)
            if href.startswith("#"):
                if href[1:] and href[1:] not in ids_by_file[key]:
                    bad.append({"href": href, "reason": "missing anchor target"})
            elif href.startswith("/"):
                path = href.split("#")[0].split("?")[0]
                if not path.startswith("/images/") and not path.startswith("/fonts/") and not path.startswith("/assets/"):
                    target = DIST / path.lstrip("/")
                    if path.endswith("/"):
                        target = target / "index.html"
                    if not target.exists():
                        bad.append({"href": href, "reason": "missing internal file"})
            elif href.startswith("http"):
                if a.get("target") != "_blank":
                    bad.append({"href": href, "reason": "external link without target=_blank"})
                elif "noopener" not in (a.get("rel") or ""):
                    bad.append({"href": href, "reason": "external link without rel=noopener"})
            elif href.startswith(("mailto:", "tel:")):
                pass
            else:
                bad.append({"href": href, "reason": "unexpected scheme"})
        res["anchors"][key] = {"count": len(anchors), "bad": bad,
                               "external": sorted({a["href"] for a in anchors if a["href"].startswith("http")}),
                               "mailto": sorted({a["href"] for a in anchors if a["href"].startswith("mailto:")}),
                               "tel": sorted({a["href"] for a in anchors if a["href"].startswith("tel:")})}
        if bad:
            all_ok = False

        # <head> metadata
        def meta_content(sel):
            el = doc.xpath(sel)
            return el[0].get("content") if el else None

        canon = doc.xpath('//link[@rel="canonical"]/@href')
        alts = {el.get("hreflang"): el.get("href") for el in doc.xpath('//link[@rel="alternate"][@hreflang]')}
        meta = {
            "lang": doc.get("lang"),
            "title": doc.xpath("string(//title)"),
            "description": meta_content('//meta[@name="description"]'),
            "robots": meta_content('//meta[@name="robots"]'),
            "canonical": canon[0] if canon else None,
            "hreflang": alts,
            "og_title": meta_content('//meta[@property="og:title"]'),
            "og_description": meta_content('//meta[@property="og:description"]'),
            "og_url": meta_content('//meta[@property="og:url"]'),
            "og_image": meta_content('//meta[@property="og:image"]'),
            "og_image_w": meta_content('//meta[@property="og:image:width"]'),
            "og_image_h": meta_content('//meta[@property="og:image:height"]'),
            "og_locale": meta_content('//meta[@property="og:locale"]'),
            "twitter_card": meta_content('//meta[@name="twitter:card"]'),
            "twitter_image": meta_content('//meta[@name="twitter:image"]'),
        }
        if route is not None:
            meta["canonical_ok"] = meta["canonical"] == DOMAIN + route
            meta["hreflang_ok"] = (
                alts.get("ko") == DOMAIN + ROUTES["ko"]
                and alts.get("en") == DOMAIN + ROUTES["en"]
                and alts.get("ja") == DOMAIN + ROUTES["ja"]
                and alts.get("x-default") == DOMAIN + ROUTES["ko"]
            )
            meta["og_image_local_exists"] = bool(meta["og_image"]) and (
                meta["og_image"].startswith(DOMAIN + "/")
                and (DIST / meta["og_image"][len(DOMAIN) + 1:]).exists()
            )
            meta["h1_count"] = len(doc.xpath("//h1"))
            if not (meta["canonical_ok"] and meta["hreflang_ok"] and meta["og_image_local_exists"] and meta["h1_count"] == 1):
                all_ok = False
        res["meta"][key] = meta

        # JSON-LD
        if key in LANGS:
            ld_text = doc.xpath('string(//script[@type="application/ld+json"])')
            try:
                ld = json.loads(ld_text)
                addr = ld.get("address", {})
                checks = {
                    "type": ld.get("@type") == "LodgingBusiness",
                    "name": ld.get("name") == "nomore",
                    "slogan": ld.get("slogan") == "nothing is more",
                    "telephone": bool(ld.get("telephone")),
                    "email": ld.get("email") == DATA["links"]["email"],
                    "priceRange": ld.get("priceRange") == DATA["site"]["priceRange"],
                    "checkinTime": ld.get("checkinTime") == "16:00",
                    "checkoutTime": ld.get("checkoutTime") == "11:00",
                    "no_street_address": "streetAddress" not in addr,
                    "no_coordinates": not any(k in ld_text.lower() for k in ["latitude", "longitude", "geo"]),
                    "address_only_dong": bool(addr.get("addressLocality")) and "연희동" in addr.get("addressLocality", "") or "Yeonhui-dong" in addr.get("addressLocality", "") or "延禧洞" in addr.get("addressLocality", ""),
                    "sameAs_4": set(ld.get("sameAs", [])) == {
                        DATA["links"]["instagram"], DATA["links"]["stayfolio"]["ko"],
                        DATA["links"]["stayfolio"]["en"], DATA["links"]["stayfolio"]["ja"]},
                }
                res["jsonld"][key] = {"checks": checks, "address": addr, "all_ok": all(checks.values())}
                if not all(checks.values()):
                    all_ok = False
            except Exception as exc:
                res["jsonld"][key] = {"error": str(exc)}
                all_ok = False
    res["all_ok"] = all_ok
    report["html_documents"] = res


def run_overflow(browser, base: str, report: dict):
    matrix = []
    for lang in LANGS:
        for w in (320, 768, 1024, 1920):
            ctx = browser.new_context(viewport={"width": w, "height": 844}, locale=LOCALES[lang])
            page, errors, _ = attach(ctx.new_page())
            goto(page, base + ROUTES[lang])
            d = page.evaluate(
                """() => ({
                  scrollWidth: document.documentElement.scrollWidth,
                  bodyScrollWidth: document.body.scrollWidth,
                  innerWidth: window.innerWidth,
                  heroWordmarkSize: getComputedStyle(document.querySelector('.hero-wordmark')).fontSize,
                  infoOpen: Array.from(document.querySelectorAll('.info-item')).map(d => d.open).filter(Boolean).length,
                  mobileBar: getComputedStyle(document.querySelector('.mobile-bar')).display,
                  primaryNav: getComputedStyle(document.querySelector('.primary-nav')).display,
                  reserveBtn: getComputedStyle(document.querySelector('.reserve-btn')).display,
                  menuBtn: getComputedStyle(document.querySelector('.menu-btn')).display
                })"""
            )
            d.update({"lang": lang, "width": w, "overflow": d["scrollWidth"] - d["innerWidth"],
                      "body_overflow": d["bodyScrollWidth"] - d["innerWidth"], "errors": errors})
            matrix.append(d)
            ctx.close()
    report["overflow_matrix"] = matrix


def run_font_audit(browser, base: str, report: dict):
    res = {}
    for lang in LANGS:
        ctx = browser.new_context(viewport={"width": 1440, "height": 900}, locale=LOCALES[lang])
        page, errors, responses = attach(ctx.new_page())
        goto(page, base + ROUTES[lang])
        page.evaluate("() => document.fonts.ready")
        page.wait_for_timeout(500)
        font_resp = [r for r in responses if "/fonts/" in r["url"]]
        d = page.evaluate(
            """() => {
              const faces = [];
              document.fonts.forEach(f => faces.push({family: f.family, weight: f.weight, status: f.status}));
              const res = performance.getEntriesByType('resource').filter(r => r.name.includes('/fonts/'));
              return {
                bodyFont: getComputedStyle(document.body).fontFamily,
                wordmarkFont: getComputedStyle(document.querySelector('.hero-wordmark')).fontFamily,
                checks: {
                  bodoni: document.fonts.check("500 100px 'Bodoni Moda'"),
                  notoKR400: document.fonts.check("400 16px 'Noto Serif KR'"),
                  notoKR500: document.fonts.check("500 16px 'Noto Serif KR'"),
                  pretendard: document.fonts.check("500 12px 'Pretendard'"),
                  notoJP: document.fonts.check("400 16px 'Noto Serif JP'")
                },
                opticalSizing: getComputedStyle(document.documentElement).fontOpticalSizing,
                fontSynthesis: getComputedStyle(document.querySelector('.story-title')).fontSynthesis, 
                faces: faces,
                resourceFonts: res.map(r => ({name: r.name.split('/').pop(), transferSize: r.transferSize, encodedBodySize: r.encodedBodySize})),
                wordmarkRendered: (() => {
                  const el = document.querySelector('.hero-wordmark');
                  const r = el.getBoundingClientRect();
                  return {w: Math.round(r.width), h: Math.round(r.height), fontSize: getComputedStyle(el).fontSize};
                })()
              };
            }"""
        )
        res[lang] = {
            "responses": sorted({r["url"].split("/")[-1]: {"status": r["status"], "ct": r["ct"]} for r in font_resp}.items()),
            "all_200": all(r["status"] == 200 for r in font_resp) and len(font_resp) > 0,
            "loaded_files": sorted({r["url"].split("/")[-1] for r in font_resp}),
            **d,
            "errors": errors,
        }
        ctx.close()
    report["fonts"] = res


def run_lang_flows(browser, base: str, report: dict):
    """Full interaction / screenshot run for each language (desktop + mobile)."""
    desktop = {}
    mobile = {}
    shots = []

    for lang in LANGS:
        # ---------------- desktop 1440x900 ----------------
        ctx = browser.new_context(viewport={"width": 1440, "height": 900}, locale=LOCALES[lang], device_scale_factor=1)
        page, errors, responses = attach(ctx.new_page())
        goto(page, base + ROUTES[lang])
        meta_expected = DATA["i18n"][lang]["meta"]
        basic = page.evaluate(
            """() => ({
              lang: document.documentElement.lang,
              title: document.title,
              desc: document.querySelector('meta[name="description"]').content,
              scrollWidth: document.documentElement.scrollWidth,
              innerWidth: window.innerWidth,
              heroHeight: Math.round(document.querySelector('.hero').getBoundingClientRect().height),
              wordmarkSize: getComputedStyle(document.querySelector('.hero-wordmark')).fontSize,
              h1: document.querySelectorAll('h1').length,
              infoOpen: Array.from(document.querySelectorAll('.info-item')).map(d => d.open),
              sticky: getComputedStyle(document.querySelector('.room-info')).position
            })"""
        )
        basic["title_ok"] = basic["title"] == meta_expected["title"]
        basic["desc_ok"] = basic["desc"] == meta_expected["description"]

        # header state + scroll spy
        header_top = page.evaluate("() => document.elementFromPoint(10, 10) && document.querySelector('#site-header').classList.contains('is-solid')")
        preload(page)
        jump_to(page, "#story", wait=500)
        header_state = page.evaluate(
            """() => ({
              solid: document.querySelector('#site-header').classList.contains('is-solid'),
              current: Array.from(document.querySelectorAll('#primary-nav a.is-current')).map(a => a.getAttribute('data-spy'))
            })"""
        )

        # make sure every image (both tabs) loads
        load_all_room_images(page)
        imgs = images_state(page)

        # screenshots: top-to-bottom + lightbox
        page.evaluate("document.documentElement.style.scrollBehavior='auto'; window.scrollTo(0,0)")
        page.wait_for_timeout(450)
        shots.append(shot(page, f"d-{lang}-01-hero.jpg"))
        jump_to(page, "#story", wait=450)
        shots.append(shot(page, f"d-{lang}-02-story.jpg"))
        jump_to(page, "#spaces", wait=450)
        shots.append(shot(page, f"d-{lang}-03-spaces.jpg"))
        page.locator('[data-room-tab="1"]').click()
        page.wait_for_timeout(550)
        jump_to(page, "#spaces", wait=450)
        shots.append(shot(page, f"d-{lang}-04-spaces-room2.jpg"))
        page.locator('[data-room-tab="0"]').click()
        page.wait_for_timeout(300)
        jump_to(page, "#hours", wait=450)
        shots.append(shot(page, f"d-{lang}-05-hours.jpg"))
        jump_to(page, "#voices", wait=450)
        shots.append(shot(page, f"d-{lang}-06-voices.jpg"))
        jump_to(page, "#info", wait=450)
        shots.append(shot(page, f"d-{lang}-07-info.jpg"))
        jump_to(page, ".contact-band", wait=450)
        shots.append(shot(page, f"d-{lang}-08-contact.jpg"))
        jump_to(page, ".site-footer", wait=450)
        shots.append(shot(page, f"d-{lang}-09-footer.jpg"))

        # tabs interaction
        tabs = {}
        page.locator('[data-room-tab="1"]').click()
        page.wait_for_timeout(350)
        tabs["after_click_tab1"] = page.evaluate(
            """() => ({
              selected: document.querySelector('[data-room-tab="1"]').getAttribute('aria-selected'),
              tab1Tabindex: document.querySelector('[data-room-tab="1"]').getAttribute('tabindex'),
              visible: ['0','1'].filter(i => !document.querySelector('.room-panel[data-room-panel="'+i+'"]').hasAttribute('hidden')),
              visibleName: document.querySelector('.room-panel:not([hidden]) .room-name').textContent.trim()
            })"""
        )
        page.locator('[data-room-tab="1"]').focus()
        page.keyboard.press("ArrowLeft")
        page.wait_for_timeout(250)
        tabs["after_arrow_left"] = page.evaluate(
            """() => ({
              selected: document.querySelector('[data-room-tab="0"]').getAttribute('aria-selected'),
              focused: document.activeElement && document.activeElement.getAttribute('data-room-tab'),
              visible: ['0','1'].filter(i => !document.querySelector('.room-panel[data-room-panel="'+i+'"]').hasAttribute('hidden'))
            })"""
        )

        # lightbox interaction
        lb = {}
        jump_to(page, "#spaces", wait=300)
        photo_alts = page.locator('#panel-nomore .g-item img').evaluate_all("els => els.map(e => e.alt)")
        plan_alt = page.locator('#panel-nomore .plan-btn').get_attribute("data-lb-alt")
        plan_label = DATA["rooms"][0]["plan"]["label"][lang]
        page.locator('#panel-nomore .g-item').first.click()
        page.wait_for_timeout(500)
        lb["open"] = page.evaluate(
            """() => ({
              hidden: document.querySelector('#lightbox').hidden,
              counter: document.querySelector('#lb-counter').textContent,
              cap: document.querySelector('#lb-cap').textContent,
              imgOk: document.querySelector('#lb-img').complete && document.querySelector('#lb-img').naturalWidth > 0,
              alt: document.querySelector('#lb-img').alt
            })"""
        )
        lb["open"]["alt_matches_first_photo"] = lb["open"]["alt"] == photo_alts[0]
        lb["open"]["counter_expected"] = f"01 / {len(photo_alts) + 1:02d}"
        lb["open"]["counter_ok"] = lb["open"]["counter"] == lb["open"]["counter_expected"]
        shots.append(shot(page, f"d-{lang}-10-lightbox.jpg"))
        page.locator("#lb-next").click()
        page.wait_for_timeout(200)
        lb["next_counter"] = page.locator("#lb-counter").text_content()
        lb["next_alt_matches_second_photo"] = page.locator("#lb-img").get_attribute("alt") == photo_alts[1]
        page.locator("#lb-prev").click()
        page.wait_for_timeout(200)
        lb["prev_counter"] = page.locator("#lb-counter").text_content()
        page.keyboard.press("Escape")
        page.wait_for_timeout(250)
        lb["closed_hidden"] = page.locator("#lightbox").is_hidden()
        # plan button opens the floor-plan slide (last slide)
        page.locator('#panel-nomore .plan-btn').click()
        page.wait_for_timeout(400)
        lb["plan"] = page.evaluate(
            """() => ({
              counter: document.querySelector('#lb-counter').textContent,
              cap: document.querySelector('#lb-cap').textContent,
              alt: document.querySelector('#lb-img').alt,
              imgOk: document.querySelector('#lb-img').complete && document.querySelector('#lb-img').naturalWidth > 0
            })"""
        )
        lb["plan"]["counter_ok"] = lb["plan"]["counter"] == f"{len(photo_alts) + 1:02d} / {len(photo_alts) + 1:02d}"
        lb["plan"]["alt_ok"] = lb["plan"]["alt"] == plan_alt
        lb["plan"]["cap_ok"] = plan_label in lb["plan"]["cap"] and DATA["i18n"][lang]["lightbox"]["planSuffix"] in lb["plan"]["cap"]
        page.keyboard.press("Escape")
        page.wait_for_timeout(200)
        # room 2 has its own slide set (9 photos + plan = 10)
        page.locator('[data-room-tab="1"]').click()
        page.wait_for_timeout(250)
        page.locator('#panel-nomore-wander .g-item').first.click()
        page.wait_for_timeout(400)
        lb["room2_open"] = page.evaluate(
            """() => ({counter: document.querySelector('#lb-counter').textContent, alt: document.querySelector('#lb-img').alt})"""
        )
        lb["room2_open"]["counter_ok"] = lb["room2_open"]["counter"] == f"01 / {len(DATA['rooms'][1]['photos']) + 1:02d}"
        page.keyboard.press("Escape")
        page.wait_for_timeout(200)
        page.locator('[data-room-tab="0"]').click()
        page.wait_for_timeout(200)

        # primary nav anchor click scrolls to the section
        page.evaluate("document.documentElement.style.scrollBehavior='auto'; window.scrollTo(0, 0)")
        page.wait_for_timeout(200)
        page.locator('#primary-nav a[href="#hours"]').click()
        page.wait_for_timeout(700)
        anchor_click = page.evaluate(
            """() => ({hash: location.hash, top: Math.round(document.querySelector('#hours').getBoundingClientRect().top), scrollY: Math.round(window.scrollY)})"""
        )
        anchor_click["ok"] = anchor_click["hash"] == "#hours" and 0 <= anchor_click["top"] <= 140 and anchor_click["scrollY"] > 100

        # language switch flow
        lang_links = page.evaluate(
            """() => Array.from(document.querySelectorAll('.lang-switch a')).map(a => ({
              lang: a.getAttribute('data-lang'), href: a.getAttribute('href'),
              active: a.classList.contains('is-active'), current: a.getAttribute('aria-current')
            }))"""
        )
        target_lang = {"ko": "en", "en": "ja", "ja": "ko"}[lang]
        lb_flow = {}
        if lang == "ko":
            # hash carry-over from /#spaces to /en/#spaces
            goto(page, base + "/#spaces")
            page.locator('.lang-switch a[data-lang="en"]').click()
            page.wait_for_load_state("networkidle")
            page.wait_for_timeout(400)
            lb_flow["hash_preserved"] = page.url.endswith("/en/#spaces")
            goto(page, base + ROUTES[lang])
        page.locator(f'.lang-switch a[data-lang="{target_lang}"]').click()
        page.wait_for_load_state("networkidle")
        page.wait_for_timeout(500)
        lb_flow["target"] = target_lang
        lb_flow["after_click"] = page.evaluate(
            """() => ({path: location.pathname, lang: document.documentElement.lang, title: document.title})"""
        )

        desktop[lang] = {"basic": basic, "header_top_solid": header_top, "header_scrolled": header_state,
                         "images": imgs, "tabs": tabs, "lightbox": lb, "anchor_click": anchor_click,
                         "lang_links": lang_links, "lang_flow": lb_flow, "errors": errors,
                         "http_errors": [r for r in responses if r["status"] >= 400]}
        ctx.close()

        # ---------------- mobile 390x844 ----------------
        ctx = browser.new_context(
            viewport={"width": 390, "height": 844}, device_scale_factor=2,
            is_mobile=True, has_touch=True, locale=LOCALES[lang],
            user_agent="Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1",
        )
        page, errors, responses = attach(ctx.new_page())
        goto(page, base + ROUTES[lang])
        mbasic = page.evaluate(
            """() => {
              const vis = el => { if (!el) return false; const r = el.getBoundingClientRect(); const s = getComputedStyle(el); return r.width > 0 && r.height > 0 && s.display !== 'none' && s.visibility !== 'hidden'; };
              return {
                lang: document.documentElement.lang,
                title: document.title,
                scrollWidth: document.documentElement.scrollWidth,
                innerWidth: window.innerWidth,
                scrollHeight: document.documentElement.scrollHeight,
                mobileBar: vis(document.querySelector('.mobile-bar')),
                desktopReserve: vis(document.querySelector('.reserve-btn')),
                primaryNav: vis(document.querySelector('.primary-nav')),
                heroHeight: Math.round(document.querySelector('.hero').getBoundingClientRect().height),
                wordmarkSize: getComputedStyle(document.querySelector('.hero-wordmark')).fontSize,
                tabs: document.querySelectorAll('.room-tab').length,
                infoOpen: Array.from(document.querySelectorAll('.info-item')).map(d => d.open),
                tabSub: document.querySelector('.room-tab .rt-sub').textContent.trim()
              };
            }"""
        )
        preload(page)
        load_all_room_images(page)
        mimgs = images_state(page)

        # screenshots mobile
        page.evaluate("document.documentElement.style.scrollBehavior='auto'; window.scrollTo(0,0)")
        page.wait_for_timeout(400)
        shots.append(shot(page, f"m-{lang}-01-hero.jpg"))
        jump_to(page, "#story", wait=400)
        shots.append(shot(page, f"m-{lang}-02-story.jpg"))
        jump_to(page, "#spaces", wait=400)
        shots.append(shot(page, f"m-{lang}-03-spaces.jpg"))
        page.locator('[data-room-tab="1"]').click()
        page.wait_for_timeout(500)
        jump_to(page, "#spaces", wait=400)
        shots.append(shot(page, f"m-{lang}-04-spaces-room2.jpg"))
        page.locator('[data-room-tab="0"]').click()
        page.wait_for_timeout(250)
        jump_to(page, "#hours", wait=400)
        shots.append(shot(page, f"m-{lang}-05-hours.jpg"))
        jump_to(page, "#voices", wait=400)
        shots.append(shot(page, f"m-{lang}-06-voices.jpg"))
        jump_to(page, "#info", wait=400)
        shots.append(shot(page, f"m-{lang}-07-info.jpg"))
        jump_to(page, ".contact-band", wait=400)
        shots.append(shot(page, f"m-{lang}-08-contact.jpg"))
        jump_to(page, ".site-footer", wait=400)
        shots.append(shot(page, f"m-{lang}-09-footer.jpg"))

        # accordion interaction (mobile)
        acc = {}
        page.evaluate("document.documentElement.style.scrollBehavior='auto'; window.scrollTo(0,0)")
        acc["initial"] = page.evaluate("() => Array.from(document.querySelectorAll('.info-item')).map(d => d.open)")
        jump_to(page, "#info", wait=250)
        second = page.locator(".info-item").nth(1)
        second.locator("summary").click()
        page.wait_for_timeout(250)
        acc["after_click_second"] = page.evaluate("() => Array.from(document.querySelectorAll('.info-item')).map(d => d.open)")

        # mobile menu interaction
        menu = {}
        page.evaluate("document.documentElement.style.scrollBehavior='auto'; window.scrollTo(0,0)")
        page.wait_for_timeout(250)
        page.locator("#menu-btn").click()
        page.wait_for_timeout(500)
        menu["open"] = page.evaluate(
            """() => ({
              hidden: document.querySelector('#mobile-menu').hidden,
              isOpen: document.querySelector('#mobile-menu').classList.contains('is-open'),
              expanded: document.querySelector('#menu-btn').getAttribute('aria-expanded'),
              links: Array.from(document.querySelectorAll('#mm-nav a')).map(a => a.getAttribute('href'))
            })"""
        )
        shots.append(shot(page, f"m-{lang}-10-menu.jpg"))
        page.keyboard.press("Escape")
        page.wait_for_timeout(500)
        menu["closed_by_escape"] = page.evaluate("() => document.querySelector('#mobile-menu').hidden")
        page.locator("#menu-btn").click()
        page.wait_for_timeout(450)
        page.locator('#mm-nav a[href="#spaces"]').click()
        page.wait_for_timeout(500)
        menu["closed_by_link"] = page.evaluate(
            """() => ({
              hidden: document.querySelector('#mobile-menu').hidden,
              hash: location.hash,
              expanded: document.querySelector('#menu-btn').getAttribute('aria-expanded')
            })"""
        )

        # mobile lightbox
        mlb = {}
        page.locator('[data-room-tab="0"]').click()
        page.wait_for_timeout(250)
        jump_to(page, "#spaces", wait=300)
        first_alt = page.locator('#panel-nomore .g-item img').first.get_attribute("alt")
        page.locator('#panel-nomore .g-item').first.click()
        page.wait_for_timeout(450)
        mlb["open"] = page.evaluate(
            """() => ({
              hidden: document.querySelector('#lightbox').hidden,
              counter: document.querySelector('#lb-counter').textContent,
              imgOk: document.querySelector('#lb-img').complete && document.querySelector('#lb-img').naturalWidth > 0,
              alt: document.querySelector('#lb-img').alt
            })"""
        )
        mlb["open"]["alt_matches_first_photo"] = mlb["open"]["alt"] == first_alt
        mlb["open"]["counter_ok"] = mlb["open"]["counter"] == f"01 / {len(DATA['rooms'][0]['photos']) + 1:02d}"
        shots.append(shot(page, f"m-{lang}-11-lightbox.jpg"))
        page.locator("#lb-next").click()
        page.wait_for_timeout(200)
        mlb["next_counter"] = page.locator("#lb-counter").text_content()
        page.locator("#lb-close").click()
        page.wait_for_timeout(250)
        mlb["closed"] = page.locator("#lightbox").is_hidden()

        mobile[lang] = {"basic": mbasic, "images": mimgs, "accordion": acc, "menu": menu,
                        "lightbox": mlb, "errors": errors,
                        "http_errors": [r for r in responses if r["status"] >= 400]}
        ctx.close()

    # ---------------- dark mode (desktop, ko) ----------------
    dark = {}
    ctx = browser.new_context(viewport={"width": 1440, "height": 900}, locale="ko-KR", color_scheme="dark")
    page, errors, responses = attach(ctx.new_page())
    goto(page, base + "/")
    preload(page)
    page.evaluate("document.documentElement.style.scrollBehavior='auto'; window.scrollTo(0,0)")
    page.wait_for_timeout(400)
    shots.append(shot(page, "d-dark-ko-01-hero.jpg"))
    jump_to(page, "#story", wait=400)
    shots.append(shot(page, "d-dark-ko-02-story.jpg"))
    jump_to(page, "#spaces", wait=400)
    shots.append(shot(page, "d-dark-ko-03-spaces.jpg"))
    jump_to(page, "#info", wait=400)
    shots.append(shot(page, "d-dark-ko-04-info.jpg"))
    dark["ko"] = {
        "bg": page.evaluate("() => getComputedStyle(document.body).backgroundColor"),
        "ink": page.evaluate("() => getComputedStyle(document.body).color"),
        "errors": errors,
        "http_errors": [r for r in responses if r["status"] >= 400],
    }
    ctx.close()

    # ---------------- 404 page ----------------
    ctx = browser.new_context(viewport={"width": 1440, "height": 900}, locale="ko-KR")
    page, errors, responses = attach(ctx.new_page())
    goto(page, base + "/404.html")
    page.wait_for_timeout(400)
    shots.append(shot(page, "d-404.jpg"))
    ctx.close()
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale="ko-KR")
    page, errors_404, responses_404 = attach(ctx.new_page())
    goto(page, base + "/404.html")
    page.wait_for_timeout(400)
    shots.append(shot(page, "m-404.jpg"))
    ctx.close()

    report["desktop"] = desktop
    report["mobile"] = mobile
    report["dark"] = dark
    report["not_found_screenshot_errors"] = errors + errors_404
    report["screenshots"] = shots


def run_no_js(browser, base: str, report: dict):
    res = {}
    for lang in LANGS:
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, java_script_enabled=False, locale=LOCALES[lang])
        page = ctx.new_page()
        page.goto(base + ROUTES[lang], wait_until="load", timeout=30000)
        page.wait_for_timeout(300)
        text = page.inner_text("body")
        keys = body_key_strings(lang)
        state = page.evaluate(
            """() => ({
              jsClass: document.documentElement.classList.contains('js'),
              tabsDisplay: getComputedStyle(document.querySelector('.room-tabs')).display,
              panel2Display: getComputedStyle(document.querySelector('.room-panel[data-room-panel="1"]')).display,
              panel2VisibleText: document.querySelector('.room-panel[data-room-panel="1"]').innerText.length,
              infoOpen: Array.from(document.querySelectorAll('.info-item')).map(d => d.open),
              infoTextLen: document.querySelector('#info-grid').innerText.length,
              bodyTextLen: document.body.innerText.length,
              menuBtnDisplay: getComputedStyle(document.querySelector('.menu-btn')).display
            })"""
        )
        res[lang] = {
            "keys_in_visible_text": {k: (k in text) for k in keys},
            "all_keys_visible": all(k in text for k in keys),
            **state,
        }
        ctx.close()
    report["no_js"] = res


def run_load_sizes(browser, base: str, report: dict):
    disk = {}
    for rel in ("index.html", "en/index.html", "ja/index.html", "404.html",
                "assets/site.css", "assets/app.js", "robots.txt", "sitemap.xml", "llms.txt"):
        p = DIST / rel
        disk[rel] = p.stat().st_size
    disk["fonts_all"] = sum(p.stat().st_size for p in (DIST / "fonts").rglob("*") if p.is_file())
    disk["images_all"] = sum(p.stat().st_size for p in (DIST / "images").rglob("*") if p.is_file())
    disk["images_original_26"] = sum(p.stat().st_size for p in (DIST / "images").glob("*") if p.is_file())
    disk["dist_total"] = sum(p.stat().st_size for p in DIST.rglob("*") if p.is_file())

    per_lang = {}
    for lang in LANGS:
        ctx = browser.new_context(viewport={"width": 1440, "height": 900}, locale=LOCALES[lang])
        page, errors, responses = attach(ctx.new_page())
        goto(page, base + ROUTES[lang])
        page.wait_for_timeout(400)
        entries = page.evaluate(
            """() => {
              const nav = performance.getEntriesByType('navigation')[0];
              const res = performance.getEntriesByType('resource').map(r => ({
                name: r.name, initiatorType: r.initiatorType, transferSize: r.transferSize,
                encodedBodySize: r.encodedBodySize, decodedBodySize: r.decodedBodySize
              }));
              return {
                nav: {name: nav.name, transferSize: nav.transferSize, encodedBodySize: nav.encodedBodySize, decodedBodySize: nav.decodedBodySize},
                res
              };
            }"""
        )
        groups = {"html": 0, "css": 0, "js": 0, "font": 0, "image": 0, "other": 0}
        files = {"font": [], "css": [], "js": [], "image": []}
        groups["html"] = entries["nav"]["decodedBodySize"] or entries["nav"]["transferSize"]
        for r in entries["res"]:
            name = r["name"].split("?")[0]
            size = r["decodedBodySize"] or r["transferSize"]
            if "/fonts/" in name:
                g = "font"; files["font"].append(name.split("/")[-1])
            elif name.endswith(".css"):
                g = "css"; files["css"].append(name.split("/")[-1])
            elif name.endswith(".js"):
                g = "js"; files["js"].append(name.split("/")[-1])
            elif re.search(r"\.(jpg|jpeg|png|webp|svg|ico)$", name):
                g = "image"; files["image"].append(name.split("/")[-1])
            else:
                g = "other"
            groups[g] += size
        non_local = [r["name"] for r in entries["res"] if not r["name"].startswith(base) and not r["name"].startswith("data:")]
        per_lang[lang] = {
            "groups_decoded_bytes": groups,
            "initial_html_css_js_fonts": groups["html"] + groups["css"] + groups["js"] + groups["font"],
            "initial_total_including_loaded_images": sum(groups.values()),
            "loaded_files": {k: sorted(set(v)) for k, v in files.items()},
            "non_local_requests": non_local,
            "errors": errors,
        }
        ctx.close()
    report["sizes"] = {"disk_bytes": disk, "first_load": per_lang}


def collect_environment(report: dict):
    import datetime
    report["generated_at"] = datetime.datetime.now().isoformat(timespec="seconds")
    report["domain"] = DOMAIN
    report["routes"] = ROUTES


def summarize(report: dict):
    """Return a compact pass/fail summary (also handy in the terminal)."""
    issues = []
    if any(report["source_grep"][l]["missing"] for l in LANGS):
        issues.append("source_grep: missing copy")
    if any(report["source_grep"][l]["has_prompt_link"] or report["source_grep"][l]["has_data_i18n"] for l in LANGS):
        issues.append("source_grep: prompt/data-i18n leftover")
    if report["static_files"]["missing_files"]:
        issues.append("static_files missing: " + ",".join(report["static_files"]["missing_files"]))
    if not report.get("html_documents", {}).get("all_ok", False):
        issues.append("html_documents check failed")
    for row in report["overflow_matrix"]:
        if row["overflow"] > 0 or row["body_overflow"] > 0 or row["errors"]:
            issues.append(f"overflow/errors {row['lang']}@{row['width']}")
    for lang in LANGS:
        d = report["desktop"][lang]
        m = report["mobile"][lang]
        f = report["fonts"][lang]
        if d["errors"] or d["http_errors"] or d["images"]["broken"]:
            issues.append(f"desktop resources {lang}")
        if m["errors"] or m["http_errors"] or m["images"]["broken"]:
            issues.append(f"mobile resources {lang}")
        if not (d["basic"]["title_ok"] and d["basic"]["desc_ok"]):
            issues.append(f"meta {lang}")
        lb = d["lightbox"]
        if not (lb["open"]["alt_matches_first_photo"] and lb["open"]["counter_ok"]
                and lb["next_alt_matches_second_photo"] and lb["plan"]["counter_ok"]
                and lb["plan"]["alt_ok"] and lb["plan"]["cap_ok"] and lb["room2_open"]["counter_ok"]
                and lb["closed_hidden"]):
            issues.append(f"lightbox {lang}")
        if d["header_top_solid"] or not d["header_scrolled"]["solid"] or d["header_scrolled"]["current"] != ["story"]:
            issues.append(f"header state/spy {lang}")
        if d["tabs"]["after_click_tab1"]["visible"] != ["1"] or d["tabs"]["after_arrow_left"]["visible"] != ["0"]:
            issues.append(f"tabs {lang}")
        if not d["anchor_click"]["ok"]:
            issues.append(f"anchor click {lang}")
        if report["sizes"]["first_load"][lang]["non_local_requests"] or report["sizes"]["first_load"][lang]["errors"]:
            issues.append(f"first-load external/error {lang}")
        if d["lang_flow"]["after_click"]["lang"] != d["lang_flow"]["target"] or d["lang_flow"]["after_click"]["path"] != ROUTES[d["lang_flow"]["target"]]:
            issues.append(f"lang switch {lang}")
        if lang == "ko" and not d["lang_flow"].get("hash_preserved"):
            issues.append("lang switch hash not preserved")
        if m["accordion"]["initial"] != [True, False, False, False, False, False, False] or m["accordion"]["after_click_second"][1] is not True:
            issues.append(f"accordion {lang}")
        if not (m["menu"]["open"]["isOpen"] and m["menu"]["closed_by_escape"] and m["menu"]["closed_by_link"]["hidden"] and m["menu"]["closed_by_link"]["hash"] == "#spaces"):
            issues.append(f"mobile menu {lang}")
        mlb = m["lightbox"]
        if not (mlb["open"]["alt_matches_first_photo"] and mlb["open"]["counter_ok"] and mlb["closed"]):
            issues.append(f"mobile lightbox {lang}")
        if m["basic"]["infoOpen"] != [True, False, False, False, False, False, False]:
            issues.append(f"mobile info initial {lang}")
        if not (m["basic"]["mobileBar"] and not m["basic"]["desktopReserve"] and not m["basic"]["primaryNav"] and m["basic"]["tabs"] == 2):
            issues.append(f"mobile layout {lang}")
        if not f["all_200"]:
            issues.append(f"fonts {lang}")
        loaded = set(f["loaded_files"])
        expected = {
            "ko": {"BodoniModa-latin-v3.woff2", "NotoSerifKR-Regular-latin.woff2", "NotoSerifKR-Regular-korean-v3.woff2",
                   "NotoSerifKR-Medium-latin.woff2", "NotoSerifKR-Medium-korean-v3.woff2",
                   "Pretendard-Regular-latin.woff2", "Pretendard-Regular-korean-v2.woff2",
                   "Pretendard-Medium-latin.woff2", "Pretendard-Medium-korean-v3.woff2"},
            "en": {"BodoniModa-latin-v3.woff2", "NotoSerifKR-Regular-latin.woff2", "NotoSerifKR-Medium-latin.woff2",
                   "Pretendard-Regular-latin.woff2", "Pretendard-Medium-latin.woff2"},
            "ja": {"BodoniModa-latin-v3.woff2", "NotoSerifKR-Regular-latin.woff2", "NotoSerifKR-Medium-latin.woff2",
                   "NotoSerifJP-Regular-v3.woff2", "Pretendard-Regular-latin.woff2", "Pretendard-Medium-latin.woff2"},
        }[lang]
        if loaded != expected:
            issues.append(f"font files {lang}: {sorted(loaded ^ expected)}")
        if any("Hahmlet" in x for x in loaded) or f.get("opticalSizing") != "none":
            issues.append(f"font regression {lang}")
        if report["dark"][lang if lang in report["dark"] else "ko"]["errors"]:
            issues.append(f"dark errors {lang}")
    for lang in LANGS:
        nj = report["no_js"][lang]
        if not nj["all_keys_visible"] or nj["jsClass"] or nj["infoOpen"].count(False) > 0 or nj["panel2Display"] == "none":
            issues.append(f"no_js {lang}")
    if report.get("not_found_screenshot_errors"):
        issues.append("404 page errors")
    return issues


def main() -> None:
    PREVIEW.mkdir(parents=True, exist_ok=True)
    for old in PREVIEW.glob("*.jpg"):
        old.unlink()

    report = {}
    collect_environment(report)
    check_source_grep(report)
    check_static_files(report)
    check_html_documents(report)

    httpd, base = start_server()
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(args=["--no-sandbox"])
            run_overflow(browser, base, report)
            run_font_audit(browser, base, report)
            run_lang_flows(browser, base, report)
            run_no_js(browser, base, report)
            run_load_sizes(browser, base, report)
            browser.close()
    finally:
        httpd.shutdown()

    report["issues"] = summarize(report)
    report["all_ok"] = len(report["issues"]) == 0
    REPORT_PATH.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(f"QA report -> {REPORT_PATH}")
    print(f"Screenshots: {len(report['screenshots'])} in {PREVIEW}")
    print("Issues:", report["issues"] if report["issues"] else "none")
    for lang in LANGS:
        d = report["desktop"][lang]
        m = report["mobile"][lang]
        print(f"[{lang}] desktop scrollWidth={d['basic']['scrollWidth']}/{d['basic']['innerWidth']} "
              f"wordmark={d['basic']['wordmarkSize']} errors={len(d['errors'])} broken={len(d['images']['broken'])} | "
              f"mobile scrollWidth={m['basic']['scrollWidth']}/{m['basic']['innerWidth']} "
              f"heroH={m['basic']['heroHeight']} errors={len(m['errors'])} broken={len(m['images']['broken'])}")
        print(f"     fonts loaded: {report['fonts'][lang]['loaded_files']} all_200={report['fonts'][lang]['all_200']}")
        s = report["sizes"]["first_load"][lang]
        print(f"     first load decoded bytes: {s['groups_decoded_bytes']} html+css+js+fonts={s['initial_html_css_js_fonts']:,}")
    dk = report["sizes"]["disk_bytes"]
    print(f"[disk] total={dk['dist_total']:,} images={dk['images_all']:,} (26 originals {dk['images_original_26']:,}) fonts={dk['fonts_all']:,}")


if __name__ == "__main__":
    main()
