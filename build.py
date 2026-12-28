#!/usr/bin/env python3
"""Static site generator for nomore — https://nomore.archilable.com

    python3 build.py            # rebuild ./dist from ./data/site.json + ./src

The build has **no third-party Python dependencies** (standard library only).
All copy, prices, policies and translations live in ``data/site.json``.
Self-hosted fonts, images, icons and OG images are checked into ``src/`` and
copied into ``dist/`` verbatim; see ``tools/`` and ``README.md`` for how to
regenerate those assets when copy or photos change.
"""
from __future__ import annotations

import datetime as _dt
import hashlib
import html
import json
import shutil
import xml.sax.saxutils as saxutils
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA_PATH = ROOT / "data" / "site.json"
SRC = ROOT / "src"
DIST = ROOT / "dist"

LANGS = ("ko", "en", "ja")

ARROW_SVG = (
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" '
    'aria-hidden="true"><path d="M7 17L17 7M9 7h8v8"/></svg>'
)
ARROW_OUT_SVG = (
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" '
    'aria-hidden="true"><path d="M7 17L17 7M9 7h8v8"/></svg>'
)
CLOSE_SVG = (
    '<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" '
    'stroke-width="1.4" aria-hidden="true"><path d="M5 5l14 14M19 5L5 19"/></svg>'
)
LB_CLOSE_SVG = (
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.4" '
    'aria-hidden="true"><path d="M5 5l14 14M19 5L5 19"/></svg>'
)
LB_PREV_SVG = (
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" '
    'aria-hidden="true"><path d="M15 4l-8 8 8 8"/></svg>'
)
LB_NEXT_SVG = (
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" '
    'aria-hidden="true"><path d="M9 4l8 8-8 8"/></svg>'
)
INSTA_SVG = (
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" '
    'aria-hidden="true"><rect x="3.5" y="3.5" width="17" height="17" rx="4.5"/>'
    '<circle cx="12" cy="12" r="4"/><circle cx="17.2" cy="6.8" r=".9" fill="currentColor" '
    'stroke="none"/></svg>'
)


def esc(value) -> str:
    """HTML-escape text for both element content and quoted attributes."""
    return html.escape("" if value is None else str(value), quote=True)


def src_url(path: str) -> str:
    """Root-relative URL for a path stored in data/site.json (e.g. images/x.jpg)."""
    if not path:
        return ""
    if path.startswith(("http://", "https://", "mailto:", "tel:", "/")):
        return path
    return "/" + path.lstrip("/")


def pick(value, lang: str):
    """Pick a localized value ({ko, en, ja}) or return a plain value as-is."""
    if isinstance(value, dict):
        if any(k in value for k in LANGS):
            return value.get(lang, value.get("ko", ""))
    return value


class Site:
    def __init__(self, data: dict):
        self.data = data
        self.brand = data["brand"]
        self.links = data["links"]
        self.site = data["site"]
        self.domain = self.site["domain"].rstrip("/")
        self.routes = self.site["routes"]
        self.langs = self.site["languages"]
        self.today = _dt.date.today().isoformat()

    # --- small data helpers -------------------------------------------------
    def T(self, lang: str, *path):
        cur = self.data["i18n"][lang]
        for key in path:
            cur = cur[key]
        return cur

    def reserve_url(self, lang: str) -> str:
        return self.links["stayfolio"].get(lang) or self.links["stayfolio"]["ko"]

    def canonical(self, lang: str) -> str:
        return self.domain + self.routes[lang]

    # --- shared fragments ---------------------------------------------------
    def lang_switch(self, lang: str, with_current: bool = True) -> str:
        parts = []
        for code in LANGS:
            label = self.site["langLabels"][code]
            active = code == lang
            attrs = [
                f'href="{esc(self.routes[code])}"',
                f'hreflang="{esc(code)}"',
                f'lang="{esc(code)}"',
                f'data-lang="{esc(code)}"',
            ]
            if active and with_current:
                attrs.append('class="is-active"')
                attrs.append('aria-current="page"')
            parts.append(f'<a {" ".join(attrs)}>{esc(label)}</a>')
            if code != LANGS[-1]:
                parts.append('<span class="sep" aria-hidden="true">/</span>')
        return "".join(parts)

    def header(self, lang: str) -> str:
        ui = self.T(lang, "ui")
        nav = self.T(lang, "nav")
        primary = "".join(
            f'<a href="{esc(n["href"])}" data-spy="{esc(n["href"].lstrip("#"))}" '
            f'aria-label="{esc(n["aria"])}">{esc(n["label"])}</a>'
            for n in nav
        )
        return f"""<header class="site-header" id="site-header">
  <div class="header-inner">
    <a class="wordmark" href="#top"><span class="logo-mark" aria-hidden="true"></span><span class="sr-only">nomore</span></a>

    <nav class="primary-nav" id="primary-nav" aria-label="Sections">{primary}</nav>

    <div class="header-actions">
      <div class="lang-switch" role="group" aria-label="{esc(ui.get("language", "Language"))}">{self.lang_switch(lang)}</div>
      <a class="reserve-btn" data-reserve href="{esc(self.reserve_url(lang))}" target="_blank" rel="noopener" aria-label="{esc(ui["reserveLong"])}"><span>{esc(ui["reserve"])}</span></a>
      <button class="menu-btn" id="menu-btn" type="button" aria-expanded="false" aria-controls="mobile-menu" aria-label="{esc(ui["menuOpen"])}">
        <span></span><span></span>
      </button>
    </div>
  </div>
</header>"""

    def mobile_menu(self, lang: str) -> str:
        ui = self.T(lang, "ui")
        nav = self.T(lang, "nav")
        mm_nav = "".join(
            f'<a href="{esc(n["href"])}" data-menu-link><span class="mm-no">{i + 1:02d}</span>'
            f'<span class="mm-label">{esc(n["aria"])}</span><span class="mm-en">{esc(n["label"])}</span></a>'
            for i, n in enumerate(nav)
        )
        return f"""<div class="mobile-menu" id="mobile-menu" hidden>
  <div class="mm-head">
    <a class="wordmark" href="#top" data-menu-link><span class="logo-mark" aria-hidden="true"></span><span class="sr-only">nomore</span></a>
    <button class="mm-close" id="mm-close" type="button" aria-label="{esc(ui["menuClose"])}">
      {CLOSE_SVG}
    </button>
  </div>
  <nav class="mm-nav" id="mm-nav" aria-label="Sections">{mm_nav}</nav>
  <div class="mm-foot">
    <a class="btn-solid mm-reserve" data-reserve href="{esc(self.reserve_url(lang))}" target="_blank" rel="noopener" aria-label="{esc(ui["reserveLong"])}"><span>{esc(ui["reserveLong"])}</span></a>
    <div class="mm-contact">
      <a href="{esc(self.links["instagram"])}" target="_blank" rel="noopener">{esc(self.links["instagramHandle"])}</a>
      <a href="mailto:{esc(self.links["email"])}">{esc(self.links["email"])}</a>
      <a href="{esc(self.links["phoneHref"])}">{esc(self.links["phone"])}</a>
    </div>
  </div>
</div>"""

    def hero(self, lang: str) -> str:
        hero = self.data["hero"]
        t = self.T(lang, "hero")
        return f"""<section class="hero" id="top" aria-label="nomore">
    <img class="hero-img" id="hero-img" src="{esc(src_url(hero["image"]))}" alt="{esc(t["alt"])}" fetchpriority="high" decoding="async">
    <div class="hero-inner">
      <div class="hero-copy">
        <p class="hero-eyebrow">{esc(t["eyebrow"])}</p>
        <h1 class="hero-wordmark"><span class="logo-mark" aria-hidden="true"></span><span class="sr-only">nomore</span></h1>
        <div class="hero-meta">
          <p class="hero-slogan">{esc(self.T(lang, "story", "quoteSlogan"))}</p>
          <p class="hero-loc">{esc(t["location"])}</p>
        </div>
      </div>
      <div class="hero-side">
        <p class="hero-caption">{esc(hero["caption"])}</p>
        <a class="scroll-cue" href="#story">
          <span>{esc(t["scroll"])}</span>
          <i aria-hidden="true"></i>
        </a>
      </div>
    </div>
  </section>"""

    def story(self, lang: str) -> str:
        t = self.T(lang, "story")
        s = self.data["story"]
        facts = "".join(f"<li>{esc(f)}</li>" for f in t["facts"])
        return f"""<section class="section story" id="story" aria-labelledby="story-heading">
    <div class="wrap">
      <header class="sec-head" data-reveal>
        <span class="sec-no">{esc(t["no"])}</span>
        <span class="sec-label">{esc(t["label"])}</span>
        <span class="sec-rule" aria-hidden="true"></span>
      </header>
      <div class="story-grid">
        <div class="story-copy" data-reveal>
          <h2 class="story-title" id="story-heading">{esc(t["heading"])}</h2>
          <div class="story-body">
            <p>{esc(t["lead"])}</p>
            <p>{esc(t["p2"])}</p>
            <p>{esc(t["p3"])}</p>
            <p>{esc(t["p4"])}</p>
          </div>
          <blockquote class="story-quote">
            <p class="quote-slogan">{esc(t["quoteSlogan"])}</p>
            <p class="quote-line">{esc(t["quote"])}</p>
            <cite class="quote-source">{esc(t["quoteSource"])}</cite>
          </blockquote>
        </div>
        <div class="story-media" data-reveal>
          <figure class="story-fig story-fig-a">
            <picture><img id="story-img-a" src="{esc(src_url(s["imageA"]["src"]))}" alt="{esc(t["altA"])}" loading="lazy" decoding="async"></picture>
            <figcaption>{esc(t["capA"])}</figcaption>
          </figure>
          <figure class="story-fig story-fig-b">
            <picture><img id="story-img-b" src="{esc(src_url(s["imageB"]["src"]))}" alt="{esc(t["altB"])}" loading="lazy" decoding="async"></picture>
            <figcaption>{esc(t["capB"])}</figcaption>
          </figure>
        </div>
      </div>
      <ul class="facts" id="facts" data-reveal>{facts}</ul>
    </div>
  </section>"""

    def spaces(self, lang: str) -> str:
        t = self.T(lang, "spaces")
        rooms = self.data["rooms"]
        spec_labels = t["specLabels"]

        tabs = []
        for i, r in enumerate(rooms):
            on = i == 0
            tabs.append(
                f'<button class="room-tab" type="button" role="tab" id="tab-{esc(r["id"])}" '
                f'aria-controls="panel-{esc(r["id"])}" aria-selected="{"true" if on else "false"}" '
                f'tabindex="{"0" if on else "-1"}" data-room-tab="{i}">'
                f'<span class="rt-name">{esc(r["name"])}</span>'
                f'<span class="rt-sub">{esc(pick(r["tabSub"], lang))}</span></button>'
            )

        panels = []
        for idx, r in enumerate(rooms):
            on = idx == 0
            specs = "".join(
                f'<div><dt>{esc(spec_labels.get(s["key"], s["key"]))}</dt>'
                f'<dd>{esc(pick(s["value"], lang))}</dd></div>'
                for s in r["specs"]
            )
            photos = r["photos"]
            count = len(photos)
            photo_buttons = []
            for i, p in enumerate(photos):
                alt = pick(p["alt"], lang)
                cap = f'{r["name"]} — {alt}'
                aria = f'{alt} — {r["name"]} {i + 1:02d}'
                photo_buttons.append(
                    f'<button type="button" class="g-item g-{esc(p["layout"])}" '
                    f'data-orient="{esc(p.get("orient", "landscape"))}" '
                    f'data-lb-room="{idx}" data-lb-index="{i}" '
                    f'data-lb-src="{esc(src_url(p["src"]))}" data-lb-alt="{esc(alt)}" '
                    f'data-lb-cap="{esc(cap)}" aria-label="{esc(aria)}">'
                    f'<img src="{esc(src_url(p["src"]))}" alt="{esc(alt)}" loading="lazy" decoding="async"></button>'
                )
            plan = r["plan"]
            plan_label = pick(plan["label"], lang)
            plan_alt = pick(plan["alt"], lang)
            plan_cap = f'{r["name"]} — {self.T(lang, "lightbox", "planSuffix")} · {plan_label}'
            view_all = str(t["viewAll"]).replace("{n}", str(count))

            panels.append(
                f'<article class="room-panel" id="panel-{esc(r["id"])}" role="tabpanel" '
                f'aria-labelledby="tab-{esc(r["id"])}" data-room-panel="{idx}"{" hidden" if not on else ""}>'
                f'<div class="room-info">'
                f'<p class="micro">{esc(pick(r["label"], lang))}</p>'
                f'<h3 class="room-name">{esc(r["name"])}</h3>'
                f'<p class="room-tagline">{esc(pick(r["tagline"], lang))}</p>'
                f'<p class="room-desc">{esc(pick(r["description"], lang))}</p>'
                f'<dl class="specs">{specs}</dl>'
                f'<div class="amenities"><h4>{esc(t["amenities"])}</h4>'
                f'<p>{esc(pick(r["amenities"], lang))}</p>'
                f'<p class="fine">{esc(t["amenitiesNote"])}</p></div>'
                f'<button type="button" class="plan-btn" data-lb-room="{idx}" data-lb-index="{count}" '
                f'data-lb-src="{esc(src_url(plan["src"]))}" data-lb-alt="{esc(plan_alt)}" '
                f'data-lb-cap="{esc(plan_cap)}" aria-label="{esc(plan_label)} — {esc(t["plan"])}">'
                f'<img src="{esc(src_url(plan["src"]))}" alt="" loading="lazy" decoding="async">'
                f'<span class="plan-text"><small>{esc(t["plan"])}</small>{esc(plan_label)}</span>'
                f'<span class="plan-arrow" aria-hidden="true">↗</span>'
                f'</button>'
                f'<p class="rate-note">{esc(t["rateNote"])}</p>'
                f'</div>'
                f'<div class="room-gallery">'
                f'<div class="gallery-head"><span>{esc(t["galleryLabel"])}</span>'
                f'<span>{count:02d} {esc(t["photosUnit"])}</span></div>'
                f'<div class="gallery" role="group" aria-label="{esc(r["name"])} {esc(t["galleryLabel"])}">'
                f'{"".join(photo_buttons)}</div>'
                f'<div class="gallery-foot"><span class="swipe micro">{esc(t["swipe"])}</span>'
                f'<button type="button" class="view-all" data-lb-room="{idx}" data-lb-index="0">{esc(view_all)}</button></div>'
                f'</div>'
                f'</article>'
            )

        return f"""<section class="section spaces" id="spaces" aria-labelledby="spaces-heading">
    <div class="wrap">
      <header class="sec-head" data-reveal>
        <span class="sec-no">{esc(t["no"])}</span>
        <span class="sec-label">{esc(t["label"])}</span>
        <span class="sec-rule" aria-hidden="true"></span>
      </header>
      <div class="sec-intro" data-reveal>
        <h2 id="spaces-heading">{esc(t["heading"])}</h2>
        <p>{esc(t["sub"])}</p>
      </div>
      <div class="room-tabs" id="room-tabs" role="tablist" aria-label="{esc(t["roomTablist"])}">{"".join(tabs)}</div>
      <div id="room-panels">{"".join(panels)}</div>
    </div>
  </section>"""

    def hours(self, lang: str) -> str:
        t = self.T(lang, "hours")
        hours = "".join(
            f'<li class="hour" data-reveal>'
            f'<p class="hour-time">{esc(h["time"])}</p>'
            f'<figure class="hour-fig"><img src="{esc(src_url(h["image"]))}" alt="{esc(pick(h["alt"], lang))}" loading="lazy" decoding="async"></figure>'
            f'<h3>{esc(pick(h["title"], lang))}</h3>'
            f'<p class="hour-desc">{esc(pick(h["body"], lang))}</p>'
            f'</li>'
            for h in self.data["hours"]
        )
        walk = "".join(
            f'<li class="walk-item">'
            f'<p class="w-name">{esc(pick(w["name"], lang))}</p>'
            f'<p class="w-cat">{esc(pick(w["category"], lang))}</p>'
            f'<p class="w-note">{esc(pick(w["note"], lang))}</p>'
            f'<a href="{esc(w["url"])}" target="_blank" rel="noopener">{esc(t["walkLink"])}{ARROW_SVG}</a>'
            f'</li>'
            for w in self.data["walk"]
        )
        return f"""<section class="section hours" id="hours" aria-labelledby="hours-heading">
    <div class="wrap">
      <header class="sec-head" data-reveal>
        <span class="sec-no">{esc(t["no"])}</span>
        <span class="sec-label">{esc(t["label"])}</span>
        <span class="sec-rule" aria-hidden="true"></span>
      </header>
      <div class="sec-intro" data-reveal>
        <h2 id="hours-heading">{esc(t["heading"])}</h2>
        <p>{esc(t["sub"])}</p>
      </div>
      <ol class="hours-strip" id="hours-strip">{hours}</ol>
      <div class="walk" data-reveal>
        <div class="walk-head">
          <h3>{esc(t["walkTitle"])}</h3>
          <p>{esc(t["walkIntro"])}</p>
        </div>
        <ul class="walk-list" id="walk-list">{walk}</ul>
        <p class="address-note">{esc(t["addressNote"])}</p>
      </div>
    </div>
  </section>"""

    def voices(self, lang: str) -> str:
        t = self.T(lang, "voices")
        rating = self.data["rating"]
        labels = t["breakdown"]
        subratings = "".join(
            f'<div><dt>{esc(labels.get(b["key"], b["key"]))}</dt><dd>{esc(b["value"])}</dd></div>'
            for b in rating["breakdown"]
        )
        quotes = "".join(
            f'<figure class="quote" data-reveal>'
            f'<blockquote>{esc(pick(r, lang))}</blockquote>'
            f'<figcaption><span class="q-room">{esc(r["room"])}</span>'
            f'<span>{esc(pick(r["date"], lang))}</span><span>{esc(t["source"])}</span></figcaption>'
            f'</figure>'
            for r in self.data["reviews"]
        )
        return f"""<section class="section voices" id="voices" aria-labelledby="voices-heading">
    <div class="wrap">
      <header class="sec-head" data-reveal>
        <span class="sec-no">{esc(t["no"])}</span>
        <span class="sec-label">{esc(t["label"])}</span>
        <span class="sec-rule" aria-hidden="true"></span>
      </header>
      <div class="voices-top" data-reveal>
        <h2 class="voices-heading" id="voices-heading">{esc(t["heading"])}</h2>
        <div class="rating-block">
          <p class="micro">{esc(t["ratingLabel"])}</p>
          <p class="rating-num"><span id="rating-score">{esc(rating["score"])}</span><small>{esc(t["outOf"])}</small></p>
          <p class="rating-count">{esc(t["reviewsCount"])}</p>
          <dl class="subratings" id="subratings">{subratings}</dl>
        </div>
      </div>
      <div class="quotes" id="quotes">{quotes}</div>
      <p class="math-note">{esc(t["mathNote"])}</p>
      <blockquote class="closing-quote" data-reveal>
        <p>{esc(t["closing"])}</p>
        <cite>{esc(t["closingSource"])}</cite>
      </blockquote>
    </div>
  </section>"""

    def info(self, lang: str) -> str:
        t = self.T(lang, "info")
        ui = self.T(lang, "ui")
        groups = []
        for g in self.data["info"]:
            items = pick(g["items"], lang)
            lis = "".join(f"<li>{esc(item)}</li>" for item in items)
            # All groups are rendered `open` so the full text is readable without
            # JavaScript; a tiny inline script collapses them on mobile before paint
            # and app.js keeps them in sync on resize.
            groups.append(
                f'<details class="info-item" open>'
                f'<summary><span class="info-title">{esc(pick(g["title"], lang))}</span>'
                f'<span class="info-icon" aria-hidden="true"></span></summary>'
                f'<div class="info-body"><ul>{lis}</ul></div></details>'
            )
        phone_href = self.links["phoneHref"]
        email = self.links["email"]
        return f"""<section class="section info" id="info" aria-labelledby="info-heading">
    <div class="wrap">
      <header class="sec-head" data-reveal>
        <span class="sec-no">{esc(t["no"])}</span>
        <span class="sec-label">{esc(t["label"])}</span>
        <span class="sec-rule" aria-hidden="true"></span>
      </header>
      <div class="sec-intro" data-reveal>
        <h2 id="info-heading">{esc(t["heading"])}</h2>
        <p>{esc(t["sub"])}</p>
      </div>
      <div class="info-grid" id="info-grid">{"".join(groups)}</div>
      <script>(function(){{if(window.matchMedia('(min-width:1024px)').matches)return;var d=document.querySelectorAll('.info-item');for(var i=0;i<d.length;i++){{d[i].open=(i===0);}}}})();</script>

      <div class="contact-band" data-reveal>
        <div class="contact-copy">
          <p class="micro">STAYFOLIO</p>
          <h3>{esc(t["reserveTitle"])}</h3>
          <p>{esc(t["reserveBody"])}</p>
        </div>
        <div class="contact-cta">
          <a class="btn-solid" data-reserve href="{esc(self.reserve_url(lang))}" target="_blank" rel="noopener" aria-label="{esc(ui["reserveLong"])}">
            <span>{esc(ui["reserveOn"])}</span>
            {ARROW_OUT_SVG}
          </a>
        </div>
        <div class="contact-channels">
          <a class="contact-channel" href="{esc(phone_href)}">
            <span class="c-label">{esc(t["phone"])}</span>
            <span class="c-value">{esc(self.links["phone"])}</span>
          </a>
          <a class="contact-channel" href="mailto:{esc(email)}">
            <span class="c-label">{esc(t["email"])}</span>
            <span class="c-value">{esc(email)}</span>
          </a>
          <a class="contact-channel" href="{esc(self.links["instagram"])}" target="_blank" rel="noopener">
            <span class="c-label">{esc(t["instagram"])}</span>
            <span class="c-value">{esc(self.links["instagramHandle"])}</span>
          </a>
        </div>
      </div>
    </div>
  </section>"""

    def footer(self, lang: str) -> str:
        t = self.T(lang, "footer")
        sf = self.links["stayfolio"]
        email = self.links["email"]
        return f"""<footer class="site-footer">
  <div class="wrap">
    <div class="footer-top">
      <div class="footer-brand">
        <p class="footer-wordmark"><span class="logo-mark" aria-hidden="true"></span><span class="sr-only">nomore</span></p>
        <p class="footer-slogan">{esc(t["tagline"])}</p>
      </div>
      <div class="footer-cols">
        <div class="footer-col">
          <h4>{esc(t["reserveLabel"])}</h4>
          <ul>
            <li><a href="{esc(sf["ko"])}" target="_blank" rel="noopener">{esc(t["stayfolioKR"])}</a></li>
            <li><a href="{esc(sf["en"])}" target="_blank" rel="noopener">{esc(t["stayfolioEN"])}</a></li>
            <li><a href="{esc(sf["ja"])}" target="_blank" rel="noopener">{esc(t["stayfolioJP"])}</a></li>
          </ul>
        </div>
        <div class="footer-col">
          <h4>{esc(t["elsewhereLabel"])}</h4>
          <ul>
            <li><a href="{esc(self.links["instagram"])}" target="_blank" rel="noopener">{esc(t["instagram"])}</a></li>
            <li><a href="mailto:{esc(email)}">{esc(t["email"])}</a></li>
            <li><a href="{esc(self.links["blog"])}" target="_blank" rel="noopener">{esc(t["blog"])}</a></li>
          </ul>
        </div>
      </div>
    </div>
    <div class="footer-bottom">
      <div class="fb-group">
        <a class="f-curated" href="https://archilable.com" target="_blank" rel="noopener">{esc(t["curated"])}</a>
        <span class="f-design">{esc(t["design"])}</span>
      </div>
      <div class="fb-group">
        <span>{esc(t["location"])}</span>
        <span>{esc(t["copyright"])}</span>
      </div>
    </div>
  </div>
</footer>"""

    def mobile_bar(self, lang: str) -> str:
        ui = self.T(lang, "ui")
        return f"""<div class="mobile-bar" role="complementary">
  <a class="mobile-reserve" data-reserve href="{esc(self.reserve_url(lang))}" target="_blank" rel="noopener" aria-label="{esc(ui["reserveLong"])}">
    <span class="mb-micro">STAYFOLIO</span>
    <span class="mb-label">{esc(ui["reserve"])}</span>
    <span class="mb-arrow" aria-hidden="true">↗</span>
  </a>
  <a class="mobile-insta" href="{esc(self.links["instagram"])}" target="_blank" rel="noopener" aria-label="Instagram @nomore_wander">
    {INSTA_SVG}
  </a>
</div>"""

    def lightbox(self, lang: str) -> str:
        ui = self.T(lang, "ui")
        lb = self.T(lang, "lightbox")
        return f"""<div class="lightbox" id="lightbox" role="dialog" aria-modal="true" aria-label="{esc(lb["dialog"])}" hidden>
  <div class="lb-top">
    <span class="lb-counter" id="lb-counter" data-counter-template="{esc(lb["counter"])}">01 / 01</span>
    <button class="lb-close" id="lb-close" type="button" aria-label="{esc(ui["close"])}">
      {LB_CLOSE_SVG}
    </button>
  </div>
  <button class="lb-nav lb-prev" id="lb-prev" type="button" aria-label="{esc(ui["prev"])}">
    {LB_PREV_SVG}
  </button>
  <figure class="lb-figure">
    <img class="lb-img" id="lb-img" alt="">
    <figcaption class="lb-cap" id="lb-cap"></figcaption>
  </figure>
  <button class="lb-nav lb-next" id="lb-next" type="button" aria-label="{esc(ui["next"])}">
    {LB_NEXT_SVG}
  </button>
</div>"""

    # --- SEO / structured data ---------------------------------------------
    def json_ld(self, lang: str) -> str:
        site = self.site
        meta = self.T(lang, "meta")
        addr = site["address"][lang]
        base = self.domain
        images = [
            base + src_url(self.data["hero"]["image"]),
            base + src_url(self.data["story"]["imageA"]["src"]),
            base + src_url(self.data["rooms"][0]["photos"][0]["src"]),
            base + src_url(self.data["rooms"][1]["photos"][0]["src"]),
        ]
        ld = {
            "@context": "https://schema.org",
            "@type": "LodgingBusiness",
            "@id": f"{base}/#lodging",
            "name": "nomore",
            "alternateName": "노모어",
            "slogan": "nothing is more",
            "description": meta["description"],
            "url": self.canonical(lang),
            "inLanguage": lang,
            "logo": f"{base}/icons/icon-512.png",
            "image": images,
            "telephone": site["telephone"],
            "email": self.links["email"],
            "priceRange": site["priceRange"],
            "currenciesAccepted": "KRW",
            "address": {
                "@type": "PostalAddress",
                "addressRegion": addr["addressRegion"],
                "addressLocality": addr["addressLocality"],
                "addressCountry": site.get("addressCountry", "KR"),
            },
            "checkinTime": "16:00",
            "checkoutTime": "11:00",
            "numberOfRooms": 2,
            "petsAllowed": False,
            "smokingAllowed": False,
            "availableLanguage": ["ko", "en", "ja"],
            "amenityFeature": [
                {"@type": "LocationFeatureSpecification", "name": "Wi-Fi", "value": True},
                {"@type": "LocationFeatureSpecification", "name": "Private kitchen", "value": True},
                {"@type": "LocationFeatureSpecification", "name": "Private bathroom", "value": True},
                {"@type": "LocationFeatureSpecification", "name": "Bluetooth speaker", "value": True},
                {"@type": "LocationFeatureSpecification", "name": "TV", "value": True},
            ],
            "sameAs": [
                self.links["instagram"],
                self.links["stayfolio"]["ko"],
                self.links["stayfolio"]["en"],
                self.links["stayfolio"]["ja"],
            ],
        }
        text = json.dumps(ld, ensure_ascii=False, indent=2).replace("</", "<\\/")
        return f'<script type="application/ld+json">\n{text}\n</script>'

    def head(self, lang: str, css_version: str) -> str:
        site = self.site
        meta = self.T(lang, "meta")
        ui = self.T(lang, "ui")
        title = meta["title"]
        desc = meta["description"]
        canonical = self.canonical(lang)
        og_locale = site["ogLocales"][lang]
        alt_locales = [site["ogLocales"][c] for c in LANGS if c != lang]
        og_image = f'{self.domain}{src_url(site["ogImage"][lang])}'
        og_alt = site["ogImageAlt"][lang]
        preload_serif = site["preloadFonts"][lang]

        hreflang = "".join(
            f'<link rel="alternate" hreflang="{code}" href="{esc(self.domain + self.routes[code])}">\n'
            for code in LANGS
        )
        hreflang += f'<link rel="alternate" hreflang="x-default" href="{esc(self.domain + self.routes[self.site["defaultLang"]])}">\n'
        alt_meta = "".join(f'<meta property="og:locale:alternate" content="{esc(v)}">\n' for v in alt_locales)

        return f"""<!DOCTYPE html>
<html lang="{esc(lang)}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<meta name="robots" content="index,follow,max-image-preview:large">
<meta name="naver-site-verification" content="7c4d9ff3ce313d9b1c90fcc582481a7c0b4fe7de">
<meta name="color-scheme" content="light dark">
<meta name="theme-color" content="#E6E7E4" media="(prefers-color-scheme: light)">
<meta name="theme-color" content="#191A19" media="(prefers-color-scheme: dark)">
<link rel="canonical" href="{esc(canonical)}">
{hreflang}<link rel="icon" href="/favicon.ico" sizes="32x32">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
<link rel="manifest" href="/site.webmanifest">
<link rel="preload" as="image" href="{esc(src_url(self.data["hero"]["image"]))}" fetchpriority="high">
<link rel="preload" as="font" type="font/woff2" href="/fonts/BodoniModa-latin-v3.woff2" crossorigin>
<link rel="preload" as="font" type="font/woff2" href="/fonts/{esc(preload_serif)}" crossorigin>
<link rel="stylesheet" href="/assets/site.css?v={esc(css_version)}">
<script>document.documentElement.classList.add('js');</script>
<meta property="og:type" content="website">
<meta property="og:site_name" content="nomore">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{esc(canonical)}">
<meta property="og:locale" content="{esc(og_locale)}">
{alt_meta}<meta property="og:image" content="{esc(og_image)}">
<meta property="og:image:width" content="{esc(site["ogImageWidth"])}">
<meta property="og:image:height" content="{esc(site["ogImageHeight"])}">
<meta property="og:image:alt" content="{esc(og_alt)}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{esc(title)}">
<meta name="twitter:description" content="{esc(desc)}">
<meta name="twitter:image" content="{esc(og_image)}">
<meta name="twitter:image:alt" content="{esc(og_alt)}">
{self.json_ld(lang)}
</head>"""

    def page(self, lang: str, css_version: str, js_version: str) -> str:
        skip = self.T(lang, "ui", "skip")
        body = "\n\n".join([
            f'<a class="skip-link" href="#main">{esc(skip)}</a>',
            self.header(lang),
            self.mobile_menu(lang),
            f'<main id="main">\n{self.hero(lang)}\n\n{self.story(lang)}\n\n{self.spaces(lang)}\n\n{self.hours(lang)}\n\n{self.voices(lang)}\n\n{self.info(lang)}\n</main>',
            self.footer(lang),
            self.mobile_bar(lang),
            self.lightbox(lang),
            f'<script src="/assets/app.js?v={esc(js_version)}"></script>',
        ])
        return self.head(lang, css_version) + "\n<body>\n\n" + body + "\n</body>\n</html>\n"

    def not_found_page(self, css_version: str) -> str:
        nf = self.data["notFound"]
        ko = nf["heading"]["ko"]
        ko_body = nf["body"]["ko"]
        return f"""<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{esc(nf["title"])}</title>
<meta name="description" content="{esc(nf["description"])}">
<meta name="robots" content="noindex,follow">
<meta name="color-scheme" content="light dark">
<meta name="theme-color" content="#E6E7E4" media="(prefers-color-scheme: light)">
<meta name="theme-color" content="#191A19" media="(prefers-color-scheme: dark)">
<link rel="icon" href="/favicon.ico" sizes="32x32">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
<link rel="manifest" href="/site.webmanifest">
<link rel="stylesheet" href="/assets/site.css?v={esc(css_version)}">
</head>
<body>

<header class="site-header is-solid">
  <div class="header-inner">
    <a class="wordmark" href="/"><span class="logo-mark" aria-hidden="true"></span><span class="sr-only">nomore</span></a>
    <div class="header-actions">
      <div class="lang-switch" role="group" aria-label="Language">{self.lang_switch("ko", with_current=False)}</div>
    </div>
  </div>
</header>

<main class="notfound" id="main">
  <div class="nf-main">
    <div class="nf-inner">
      <p class="nf-eyebrow">404 — nomore</p>
      <p class="nf-code" aria-hidden="true">404</p>
      <h1 class="nf-title">{esc(ko)}</h1>
      <p class="nf-body">{esc(ko_body)}</p>
      <nav class="nf-links" aria-label="Language">
        <a href="/" lang="ko">{esc(nf["home"]["ko"])}</a>
        <a href="/en/" lang="en">{esc(nf["home"]["en"])}</a>
        <a href="/ja/" lang="ja">{esc(nf["home"]["ja"])}</a>
      </nav>
      <p class="nf-alt">
        <span lang="en">{esc(nf["heading"]["en"])} {esc(nf["body"]["en"])}</span>
        <span lang="ja">{esc(nf["heading"]["ja"])} {esc(nf["body"]["ja"])}</span>
      </p>
    </div>
  </div>
  <footer class="nf-footer">
    <div class="wrap">
      <a href="https://archilable.com" target="_blank" rel="noopener">curated with ARCHILABLE</a>
      <span>Yeonhui-dong, Seodaemun-gu, Seoul</span>
    </div>
  </footer>
</main>

</body>
</html>
"""

    # --- robots / sitemap / llms / manifest ---------------------------------
    def robots_txt(self) -> str:
        return (
            "User-agent: *\n"
            "Allow: /\n"
            "\n"
            f"Sitemap: {self.domain}/sitemap.xml\n"
        )

    def sitemap_xml(self) -> str:
        urls = []
        for lang in LANGS:
            loc = self.canonical(lang)
            alts = "\n".join(
                f'    <xhtml:link rel="alternate" hreflang="{code}" href="{saxutils.escape(self.canonical(code))}"/>'
                for code in LANGS
            )
            alts += f'\n    <xhtml:link rel="alternate" hreflang="x-default" href="{saxutils.escape(self.canonical(self.site["defaultLang"]))}"/>'
            priority = "1.0" if lang == self.site["defaultLang"] else "0.9"
            urls.append(
                "  <url>\n"
                f"    <loc>{saxutils.escape(loc)}</loc>\n"
                f"{alts}\n"
                f"    <lastmod>{self.today}</lastmod>\n"
                "    <changefreq>monthly</changefreq>\n"
                f"    <priority>{priority}</priority>\n"
                "  </url>"
            )
        return (
            '<?xml version="1.0" encoding="UTF-8"?>\n'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
            'xmlns:xhtml="http://www.w3.org/1999/xhtml">\n'
            + "\n".join(urls)
            + "\n</urlset>\n"
        )

    def llms_txt(self) -> str:
        d = self.data
        sf = self.links["stayfolio"]
        room_en = d["rooms"]
        r0, r1 = room_en[0], room_en[1]
        line = []
        line.append("# nomore — nothing is more\n")
        line.append(
            "> nomore is a two-guest stay in a restored red-brick house in Yeonhui-dong, "
            "Seodaemun-gu, Seoul, South Korea. Opened in 2021 as the first model of the Red Brick "
            "House movement, it has two separately bookable rooms: nomore on the first floor and "
            "the duplex nomore wander with a private rooftop.\n"
        )
        line.append("## Key facts\n")
        line.append("- Name: nomore (Korean: 노모어)")
        line.append("- Slogan: nothing is more")
        line.append("- Design: Lee Sangmuk and Jang Yonghae (co-designed during their time at STAYFOLIO)")
        line.append(
            "- Location: Yeonhui-dong, Seodaemun-gu, Seoul, South Korea. The detailed street "
            "address is shared through STAYFOLIO after a reservation is confirmed; no street "
            "address or coordinates are published on this site."
        )
        line.append("- Rooms: 2 rooms, each for 2 guests (standard 2 / maximum 2)")
        line.append(
            f"  - {r0['name']} (1F, approx. 41 m²): queen bed, private kitchen and bathroom, "
            "round dining table, long horizontal windows; rates from KRW 220,000 per night"
        )
        line.append(
            f"  - {r1['name']} (2F duplex, approx. 44 m², private rooftop): queen bed, island "
            "kitchen, private bathroom, interior stairs, private rooftop deck; rates from "
            "KRW 270,000 per night"
        )
        line.append(
            f"- Rates: {self.site['priceRange']} per night depending on day and season; "
            "check the STAYFOLIO booking page for exact availability and rates."
        )
        line.append("- Check-in 16:00 / Check-out 11:00 (early check-in and late check-out are not available)")
        line.append(
            f"- Rating: {d['rating']['score']} / 5.0 from {d['rating']['count']} guest reviews on STAYFOLIO"
        )
        line.append("- Policies: no children under 12 (no-kids zone), no pets, no smoking indoors, "
                     "no visitors beyond the reservation, no strong-smelling cooking; from 3 days before check-in, "
                     "changes and refunds are not available.")
        line.append(f"- Telephone: {d['links']['phone']} ({self.site['telephone']})")
        line.append(f"- Email: {d['links']['email']}")
        line.append(f"- Instagram: {d['links']['instagramHandle']} ({d['links']['instagram']})")
        line.append("- Booking: STAYFOLIO only (no on-site payment or booking engine)\n")
        line.append("## Pages\n")
        line.append(f"- [nomore — 한국어 (default)]({self.canonical('ko')})")
        line.append(f"- [nomore — English]({self.canonical('en')})")
        line.append(f"- [nomore — 日本語]({self.canonical('ja')})")
        line.append("")
        line.append("## Booking & links\n")
        line.append(f"- STAYFOLIO KR: {sf['ko']}")
        line.append(f"- STAYFOLIO EN: {sf['en']}")
        line.append(f"- STAYFOLIO JP: {sf['ja']}")
        line.append(f"- Instagram: {d['links']['instagram']}")
        line.append("- Curated with ARCHILABLE: https://archilable.com")
        line.append(f"- Archive (DESIGNTRIP): {d['links']['blog']}")
        line.append(f"- Sitemap: {self.domain}/sitemap.xml")
        line.append("")
        return "\n".join(line)

    def webmanifest(self) -> str:
        name = self.brand["wordmark"]
        manifest = {
            "name": name,
            "short_name": name,
            "description": self.data["i18n"]["ko"]["meta"]["description"],
            "lang": "ko",
            "dir": "ltr",
            "start_url": "/",
            "scope": "/",
            "display": "standalone",
            "background_color": "#E6E7E4",
            "theme_color": "#E6E7E4",
            "icons": [
                {"src": "/icons/icon-192.png", "sizes": "192x192", "type": "image/png", "purpose": "any"},
                {"src": "/icons/icon-512.png", "sizes": "512x512", "type": "image/png", "purpose": "any"},
                {"src": "/favicon.svg", "sizes": "any", "type": "image/svg+xml"},
            ],
        }
        return json.dumps(manifest, ensure_ascii=False, indent=2) + "\n"


def version_of(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:10]


REQUIRED_FONTS = (
    "BodoniModa-latin-v3.woff2",
    "NotoSerifKR-Regular-latin.woff2",
    "NotoSerifKR-Regular-korean-v3.woff2",
    "NotoSerifKR-Medium-latin.woff2",
    "NotoSerifKR-Medium-korean-v3.woff2",
    "NotoSerifJP-Regular-v3.woff2",
    "Pretendard-Regular-latin.woff2",
    "Pretendard-Regular-korean-v2.woff2",
    "Pretendard-Medium-latin.woff2",
    "Pretendard-Medium-korean-v3.woff2",
)


def check_sources(data: dict) -> None:
    missing = []
    for rel in ("styles.css", "app.js", "images", "fonts", "static"):
        if not (SRC / rel).exists():
            missing.append(str(SRC / rel))
    for name in REQUIRED_FONTS:
        if not (SRC / "fonts" / name).exists():
            missing.append(str(SRC / "fonts" / name))
    for lang in LANGS:
        og = SRC / data["site"]["ogImage"][lang]
        if not og.exists():
            missing.append(str(og))
    # every image referenced in site.json must exist in src/images/
    image_refs = {data["hero"]["image"], data["story"]["imageA"]["src"], data["story"]["imageB"]["src"]}
    for r in data["rooms"]:
        image_refs.add(r["plan"]["src"])
        image_refs.update(p["src"] for p in r["photos"])
    for h in data["hours"]:
        image_refs.add(h["image"])
    for rel in sorted(image_refs):
        if not (SRC / rel).exists():
            missing.append(str(SRC / rel))
    for rel in ("favicon.ico", "favicon.svg", "apple-touch-icon.png", "icons/icon-192.png", "icons/icon-512.png"):
        if not (SRC / "static" / rel).exists():
            missing.append(str(SRC / "static" / rel))
    if missing:
        raise SystemExit(
            "Missing build inputs:\n  - " + "\n  - ".join(missing) +
            "\nRun the helper scripts in tools/ (see README.md) to generate them."
        )


def main() -> None:
    data = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    check_sources(data)
    site = Site(data)

    css_text = (SRC / "styles.css").read_text(encoding="utf-8").strip() + "\n"
    js_text = (SRC / "app.js").read_text(encoding="utf-8").strip() + "\n"
    css_version = version_of(css_text)
    js_version = version_of(js_text)

    # Start from a clean dist/ so deleted content never lingers.
    if DIST.exists():
        shutil.rmtree(DIST)
    (DIST / "assets").mkdir(parents=True)
    (DIST / "en").mkdir(parents=True)
    (DIST / "ja").mkdir(parents=True)

    # Static assets: images, fonts, icons, hosting files
    shutil.copytree(SRC / "images", DIST / "images")
    shutil.copytree(SRC / "fonts", DIST / "fonts")
    shutil.copytree(SRC / "static" / "icons", DIST / "icons")
    for name in ("favicon.ico", "favicon.svg", "apple-touch-icon.png", "_headers", "_redirects", "CNAME"):
        shutil.copy2(SRC / "static" / name, DIST / name)
    (DIST / ".nojekyll").write_text("", encoding="utf-8")

    # CSS / JS
    (DIST / "assets" / "site.css").write_text(css_text, encoding="utf-8")
    (DIST / "assets" / "app.js").write_text(js_text, encoding="utf-8")

    # Pages (ko is /, en is /en/, ja is /ja/)
    routes = data["site"]["routes"]
    for lang in LANGS:
        rel = routes[lang].strip("/")
        target = DIST / rel / "index.html" if rel else DIST / "index.html"
        target.write_text(site.page(lang, css_version, js_version), encoding="utf-8")

    # 404 and machine-readable files
    (DIST / "404.html").write_text(site.not_found_page(css_version), encoding="utf-8")
    (DIST / "robots.txt").write_text(site.robots_txt(), encoding="utf-8")
    (DIST / "sitemap.xml").write_text(site.sitemap_xml(), encoding="utf-8")
    (DIST / "llms.txt").write_text(site.llms_txt(), encoding="utf-8")
    (DIST / "site.webmanifest").write_text(site.webmanifest(), encoding="utf-8")

    # Summary
    def dir_size(path: Path) -> int:
        return sum(p.stat().st_size for p in path.rglob("*") if p.is_file())

    print(f"Built {DIST}")
    print(f"  HTML   : {(DIST / 'index.html').stat().st_size:,} / {(DIST / 'en/index.html').stat().st_size:,} / "
          f"{(DIST / 'ja/index.html').stat().st_size:,} bytes (ko/en/ja)")
    print(f"  CSS/JS : {(DIST / 'assets/site.css').stat().st_size:,} / {(DIST / 'assets/app.js').stat().st_size:,} bytes")
    print(f"  Images : {dir_size(DIST / 'images'):,} bytes")
    print(f"  Fonts  : {dir_size(DIST / 'fonts'):,} bytes")
    print(f"  Total  : {dir_size(DIST):,} bytes")


if __name__ == "__main__":
    main()
