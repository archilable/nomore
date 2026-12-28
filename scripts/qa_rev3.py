#!/usr/bin/env python3
"""rev3 focused verification for nomore site.

Checks the three 2026-12-28 revisions on the built dist/ at 390x844 (mobile)
and 1440x900 (PC) for ko / en / ja:
  1. designer credit (STORY sentence + footer credit, curated kept)
  2. rates (220,000 / 270,000, no old prices, no discount prices)
  3. replacement photos (hour-morning-window.jpg, wander-09-vanity.jpg)
Writes screenshots + report to work/nomore-site/preview-rev3/.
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

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"
OUT = ROOT / "preview-rev3"
DATA = json.loads((ROOT / "data" / "site.json").read_text(encoding="utf-8"))
ROUTES = DATA["site"]["routes"]
LANGS = DATA["site"]["languages"]
LOCALES = {"ko": "ko-KR", "en": "en-US", "ja": "ja-JP"}

EXPECT = {
    "ko": {
        "story": "스테이폴리오 시절 이상묵과 장용해가 함께 디자인했습니다.",
        "design": "디자인 | 이상묵, 장용해(스테이폴리오 시절)",
        "rate0": "220,000원~",
        "rate1": "270,000원~",
    },
    "en": {
        "story": "The space was co-designed by Lee Sangmuk and Jang Yonghae during their time at STAYFOLIO.",
        "design": "Design | Lee Sangmuk, Jang Yonghae (STAYFOLIO era)",
        "rate0": "from KRW 220,000",
        "rate1": "from KRW 270,000",
    },
    "ja": {
        "story": "ステイフォリオ時代にイ・サンムクとチャン・ヨンヘが共同でデザインしました。",
        "design": "デザイン | イ・サンムク、チャン・ヨンヘ（ステイフォリオ時代）",
        "rate0": "220,000ウォン〜",
        "rate1": "270,000ウォン〜",
    },
}
FORBIDDEN = ["200,000", "250,000", "280,000", "hour-morning.jpg", "wander-09-bath.jpg"]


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
    page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("requestfailed", lambda r: errors.append("requestfailed " + r.url))
    return page, errors


def preload(page):
    page.evaluate("document.documentElement.style.scrollBehavior='auto'")
    h = page.evaluate("document.documentElement.scrollHeight")
    vh = page.evaluate("window.innerHeight")
    y = 0
    while y < h:
        page.evaluate("(y) => window.scrollTo(0, y)", y)
        page.wait_for_timeout(90)
        y += int(vh * 0.8)
    page.evaluate("window.scrollTo(0, 0)")
    page.wait_for_timeout(250)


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
    page.wait_for_timeout(350)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for old in OUT.glob("*.jpg"):
        old.unlink()
    httpd, base = start_server()
    report = {"checks": {}, "screenshots": []}

    def shot(page, name):
        p = OUT / name
        page.screenshot(path=str(p), type="jpeg", quality=86)
        report["screenshots"].append(str(p.relative_to(ROOT)))

    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(args=["--no-sandbox"])
            for mode, vp in (("m", {"width": 390, "height": 844}), ("d", {"width": 1440, "height": 900})):
                for lang in LANGS:
                    ctx = browser.new_context(viewport=vp, locale=LOCALES[lang], device_scale_factor=1)
                    page, errors = attach(ctx.new_page())
                    page.goto(base + ROUTES[lang], wait_until="networkidle", timeout=30000)
                    page.wait_for_timeout(500)
                    page.evaluate("() => document.fonts.ready")
                    preload(page)

                    # load every lazy image: visit both room tabs and swipe each gallery
                    for idx in (1, 0):
                        page.locator("#tab-" + ("nomore-wander" if idx == 1 else "nomore")).click()
                        page.wait_for_timeout(400)
                        page.evaluate(
                            """(i) => {
                              const g = document.querySelector('.room-panel[data-room-panel="' + i + '"] .gallery');
                              const p = document.querySelector('.room-panel[data-room-panel="' + i + '"]');
                              if (p) p.scrollIntoView();
                              if (g) g.scrollLeft = g.scrollWidth;
                            }""",
                            idx,
                        )
                        page.wait_for_timeout(650)
                        page.evaluate(
                            """(i) => {
                              const g = document.querySelector('.room-panel[data-room-panel="' + i + '"] .gallery');
                              if (g) g.scrollLeft = 0;
                            }""",
                            idx,
                        )
                        page.wait_for_timeout(250)

                    text = page.evaluate("() => document.body.innerText.replace(/\\u00a0/g, ' ')")
                    spec_texts = page.evaluate(
                        """() => ({
                          r0: document.querySelector('#panel-nomore .specs').textContent.replace(/\\s+/g, ' '),
                          r1: document.querySelector('#panel-nomore-wander .specs').textContent.replace(/\\s+/g, ' '),
                        })"""
                    )
                    exp = EXPECT[lang]
                    chk = {
                        "story_sentence": exp["story"] in text,
                        "footer_design": exp["design"] in text,
                        "curated_kept": "curated with ARCHILABLE" in text,
                        "rate0": exp["rate0"] in spec_texts["r0"],
                        "rate1": exp["rate1"] in spec_texts["r1"],
                        "spec0": spec_texts["r0"],
                        "spec1": spec_texts["r1"],
                        "forbidden_hits": [f for f in FORBIDDEN if f in text or f in spec_texts["r0"] or f in spec_texts["r1"]],
                    }

                    imgs = page.evaluate(
                        """() => {
                          const out = [];
                          document.querySelectorAll('img').forEach(i => {
                            const s = i.getAttribute('src') || '';
                            if (s) out.push({src: s, complete: i.complete, nw: i.naturalWidth});
                          });
                          const lb = Array.from(document.querySelectorAll('[data-lb-src]')).map(b => b.getAttribute('data-lb-src'));
                          return {imgs: out, lb};
                        }"""
                    )
                    srcs = [i["src"] for i in imgs["imgs"]]
                    chk["images_total_refs"] = len(srcs)
                    chk["images_unique"] = len(set(srcs)) == len(srcs)
                    chk["images_dupes"] = sorted({s for s in srcs if srcs.count(s) > 1})
                    chk["broken_images"] = [i["src"] for i in imgs["imgs"] if not i["complete"] or i["nw"] == 0]
                    chk["lb_srcs_match_imgs"] = set(imgs["lb"]) <= set(srcs) and len(imgs["lb"]) == len(set(imgs["lb"])) and len(imgs["lb"]) == 19
                    chk["has_new_hour_img"] = "/images/hour-morning-window.jpg" in srcs
                    chk["has_new_wander_img"] = "/images/wander-09-vanity.jpg" in srcs
                    chk["old_img_refs"] = [s for s in srcs + imgs["lb"] if s.endswith("hour-morning.jpg") or s.endswith("wander-09-bath.jpg")]
                    chk["console_errors"] = errors

                    # 1) STORY
                    scroll_to(page, "#story")
                    shot(page, f"{mode}-{lang}-story.jpg")

                    # 2) SPACES pricing (room 1 specs) + wander gallery #9
                    scroll_to(page, "#panel-nomore .specs", pad=70)
                    shot(page, f"{mode}-{lang}-rate-nomore.jpg")
                    page.locator("#tab-nomore-wander").click()
                    page.wait_for_timeout(450)
                    scroll_to(page, "#panel-nomore-wander .specs", pad=70)
                    shot(page, f"{mode}-{lang}-rate-wander.jpg")

                    # wander gallery #9
                    page.evaluate(
                        """() => {
                          const g = document.querySelector('#panel-nomore-wander .gallery');
                          if (g) g.scrollLeft = g.scrollWidth;
                        }"""
                    )
                    page.wait_for_timeout(500)
                    scroll_to(page, '#panel-nomore-wander .g-item[data-lb-index="8"]', pad=120)
                    page.wait_for_timeout(300)
                    shot(page, f"{mode}-{lang}-wander-gallery-09.jpg")

                    # lightbox for #9 (shows caption/alt)
                    page.locator('#panel-nomore-wander .g-item[data-lb-index="8"]').click()
                    page.wait_for_timeout(600)
                    lb = page.evaluate(
                        """() => {
                          const lb = document.getElementById('lightbox');
                          const img = document.getElementById('lb-img');
                          const cap = document.getElementById('lb-cap');
                          return {hidden: lb.hidden, src: img.getAttribute('src'), alt: img.getAttribute('alt'), cap: cap.textContent,
                                  nw: img.naturalWidth, counter: document.getElementById('lb-counter').textContent};
                        }"""
                    )
                    chk["lightbox9"] = lb
                    shot(page, f"{mode}-{lang}-wander-09-lightbox.jpg")
                    page.keyboard.press("Escape")
                    page.wait_for_timeout(350)

                    # 3) HOURS 08:00
                    page.locator("#tab-nomore").click()
                    page.wait_for_timeout(250)
                    scroll_to(page, "#hours .hour:first-child", pad=70)
                    page.wait_for_timeout(300)
                    shot(page, f"{mode}-{lang}-hours-0800.jpg")

                    # 4) FOOTER
                    page.evaluate(
                        """() => {
                          document.documentElement.style.scrollBehavior='auto';
                          window.scrollTo(0, document.documentElement.scrollHeight);
                        }"""
                    )
                    page.wait_for_timeout(450)
                    shot(page, f"{mode}-{lang}-footer.jpg")
                    fb = page.evaluate(
                        """() => {
                          const fb = document.querySelector('.footer-bottom');
                          const r = fb.getBoundingClientRect();
                          return {text: fb.innerText.replace(/\\s+/g, ' ').trim(), w: Math.round(r.width), h: Math.round(r.height),
                                  overflowX: fb.scrollWidth > fb.clientWidth + 1};
                        }"""
                    )
                    chk["footer_bottom"] = fb

                    report["checks"][f"{mode}-{lang}"] = chk
                    ctx.close()
            browser.close()
    finally:
        httpd.shutdown()

    issues = []
    for key, chk in report["checks"].items():
        if not chk["story_sentence"]:
            issues.append(f"{key}: story sentence missing")
        if not chk["footer_design"]:
            issues.append(f"{key}: footer design missing")
        if not chk["curated_kept"]:
            issues.append(f"{key}: curated missing")
        if not (chk["rate0"] and chk["rate1"]):
            issues.append(f"{key}: rate missing")
        if chk["forbidden_hits"]:
            issues.append(f"{key}: forbidden {chk['forbidden_hits']}")
        if not chk["images_unique"]:
            issues.append(f"{key}: duplicate image refs {chk['images_dupes']}")
        if not chk["lb_srcs_match_imgs"]:
            issues.append(f"{key}: lightbox src set mismatch")
        if chk["broken_images"]:
            issues.append(f"{key}: broken images {chk['broken_images']}")
        if not (chk["has_new_hour_img"] and chk["has_new_wander_img"]):
            issues.append(f"{key}: new images missing from DOM")
        if chk["old_img_refs"]:
            issues.append(f"{key}: old image refs {chk['old_img_refs']}")
        if chk["console_errors"]:
            issues.append(f"{key}: console errors {chk['console_errors']}")
        lb = chk.get("lightbox9", {})
        if lb.get("hidden") or not (lb.get("src") or "").endswith("/images/wander-09-vanity.jpg") or lb.get("nw", 0) == 0:
            issues.append(f"{key}: lightbox #9 wrong {lb}")
        if chk["footer_bottom"].get("overflowX"):
            issues.append(f"{key}: footer overflow")

    report["issues"] = issues
    report["ok"] = not issues
    (OUT / "qa-rev3-report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"ok": report["ok"], "issues": issues, "screenshots": len(report["screenshots"])}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
