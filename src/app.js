/* ==========================================================================
   nomore — static site interactions
   All copy lives in the pre-rendered HTML; this script only enhances it:
   room tabs, lightbox, mobile menu, mobile accordion, scroll-spy header.
   Without JavaScript the full text stays readable (see styles.css no-JS rules).
   ========================================================================== */
(function () {
  'use strict';

  var $ = function (s, root) { return (root || document).querySelector(s); };
  var $$ = function (s, root) { return Array.prototype.slice.call((root || document).querySelectorAll(s)); };
  var pad2 = function (n) { return (n < 10 ? '0' : '') + n; };

  var state = {
    activeRoom: 0,
    menuOpen: false,
    lb: null,
    infoDesktop: null
  };

  /* ---------- Language switch: keep the current section anchor ---------- */
  $$('a[data-lang]').forEach(function (a) {
    a.addEventListener('click', function () {
      var href = a.getAttribute('href') || '';
      if (location.hash && href.indexOf('#') === -1) {
        a.setAttribute('href', href + location.hash);
      }
    });
  });

  /* ---------- Room tabs ---------- */
  var tabs = $$('[data-room-tab]');
  var panels = $$('[data-room-panel]');

  function setActiveRoom(idx, focusTab) {
    if (idx < 0 || idx >= tabs.length) return;
    state.activeRoom = idx;
    tabs.forEach(function (tab) {
      var on = Number(tab.getAttribute('data-room-tab')) === idx;
      tab.setAttribute('aria-selected', on ? 'true' : 'false');
      tab.setAttribute('tabindex', on ? '0' : '-1');
      if (on && focusTab) tab.focus();
    });
    panels.forEach(function (panel) {
      var on = Number(panel.getAttribute('data-room-panel')) === idx;
      if (on) panel.removeAttribute('hidden'); else panel.setAttribute('hidden', '');
    });
  }

  var tabsEl = $('#room-tabs');
  if (tabsEl) {
    tabsEl.addEventListener('click', function (e) {
      var tab = e.target.closest('[data-room-tab]');
      if (tab) setActiveRoom(Number(tab.getAttribute('data-room-tab')));
    });
    tabsEl.addEventListener('keydown', function (e) {
      var tab = e.target.closest('[data-room-tab]');
      if (!tab) return;
      var i = Number(tab.getAttribute('data-room-tab'));
      if (e.key === 'ArrowRight' || e.key === 'ArrowDown') { e.preventDefault(); setActiveRoom((i + 1) % tabs.length, true); }
      if (e.key === 'ArrowLeft' || e.key === 'ArrowUp') { e.preventDefault(); setActiveRoom((i - 1 + tabs.length) % tabs.length, true); }
      if (e.key === 'Home') { e.preventDefault(); setActiveRoom(0, true); }
      if (e.key === 'End') { e.preventDefault(); setActiveRoom(tabs.length - 1, true); }
    });
  }

  /* ---------- Information accordion (mobile) / expanded list (desktop) ---------- */
  var infoItems = $$('.info-item');

  function syncInfoOpen(force) {
    var desktop = window.matchMedia('(min-width:1024px)').matches;
    if (!force && state.infoDesktop === desktop) return;
    state.infoDesktop = desktop;
    infoItems.forEach(function (d, i) {
      if (desktop) d.open = true;
      else if (force) d.open = i === 0;
    });
  }

  /* ---------- Reveal on scroll ---------- */
  function setupReveal() {
    var els = $$('[data-reveal]:not(.is-in)');
    if (!('IntersectionObserver' in window) || window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
      els.forEach(function (e) { e.classList.add('is-in'); });
      return;
    }
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) {
        if (en.isIntersecting) { en.target.classList.add('is-in'); io.unobserve(en.target); }
      });
    }, { rootMargin: '0px 0px -6% 0px', threshold: 0.04 });
    els.forEach(function (e) { io.observe(e); });
  }

  /* ---------- Header solid state + scroll spy ---------- */
  var header = $('#site-header');
  var spySections = ['story', 'spaces', 'hours', 'voices', 'info'];

  function onScroll() {
    if (!header) return;
    var y = window.scrollY || window.pageYOffset || 0;
    header.classList.toggle('is-solid', y > 36);
    var offset = window.innerWidth >= 1024 ? 110 : 90;
    var current = '';
    for (var i = 0; i < spySections.length; i++) {
      var el = document.getElementById(spySections[i]);
      if (el && el.getBoundingClientRect().top <= offset) current = spySections[i];
    }
    if ((window.innerHeight + y) >= document.documentElement.scrollHeight - 4) current = spySections[spySections.length - 1];
    $$('#primary-nav a').forEach(function (a) {
      a.classList.toggle('is-current', a.getAttribute('data-spy') === current);
    });
  }

  var ticking = false;
  window.addEventListener('scroll', function () {
    if (ticking) return;
    ticking = true;
    requestAnimationFrame(function () { onScroll(); ticking = false; });
  }, { passive: true });

  /* ---------- Mobile menu ---------- */
  var menu = $('#mobile-menu');
  var menuBtn = $('#menu-btn');

  function openMenu() {
    state.menuOpen = true;
    menu.hidden = false;
    document.body.classList.add('menu-open');
    requestAnimationFrame(function () { menu.classList.add('is-open'); });
    menuBtn.setAttribute('aria-expanded', 'true');
    var closeBtn = $('#mm-close');
    if (closeBtn) closeBtn.focus({ preventScroll: true });
  }

  function closeMenu(returnFocus) {
    if (!state.menuOpen) return;
    state.menuOpen = false;
    menu.classList.remove('is-open');
    document.body.classList.remove('menu-open');
    menuBtn.setAttribute('aria-expanded', 'false');
    setTimeout(function () { if (!state.menuOpen) menu.hidden = true; }, 300);
    if (returnFocus !== false && menuBtn) menuBtn.focus({ preventScroll: true });
  }

  if (menu && menuBtn) {
    menuBtn.addEventListener('click', function () { state.menuOpen ? closeMenu() : openMenu(); });
    var mmClose = $('#mm-close');
    if (mmClose) mmClose.addEventListener('click', function () { closeMenu(); });
    menu.addEventListener('click', function (e) {
      if (e.target.closest('[data-menu-link]') || e.target.closest('a[href^="#"]')) closeMenu(false);
    });
  }

  /* ---------- Lightbox ---------- */
  var lb = $('#lightbox');
  var lbImg = $('#lb-img');
  var lbCap = $('#lb-cap');
  var lbCounter = $('#lb-counter');

  function slidesFor(roomIndex) {
    var panel = $('.room-panel[data-room-panel="' + roomIndex + '"]');
    if (!panel) return [];
    // Sort by data-lb-index: the floor-plan button sits in .room-info (before
    // .room-gallery in the DOM) but is always the last slide (index = photo count).
    return $$('.g-item, .plan-btn', panel).map(function (el) {
      var img = el.querySelector('img');
      return {
        idx: Number(el.getAttribute('data-lb-index')),
        src: el.getAttribute('data-lb-src') || (img && img.getAttribute('src')) || '',
        alt: el.getAttribute('data-lb-alt') || (img && img.getAttribute('alt')) || '',
        cap: el.getAttribute('data-lb-cap') || ''
      };
    }).filter(function (s) { return !!s.src && !isNaN(s.idx); })
      .sort(function (a, b) { return a.idx - b.idx; })
      .map(function (s) { return { src: s.src, alt: s.alt, cap: s.cap }; });
  }

  function updateLb() {
    if (!state.lb) return;
    var s = state.lb.slides[state.lb.index];
    if (!s) return;
    lbImg.src = s.src;
    lbImg.alt = s.alt;
    lbCap.textContent = s.cap;
    var pattern = (lbCounter && lbCounter.getAttribute('data-counter-template')) || '{i} / {n}';
    lbCounter.textContent = pattern.replace('{i}', pad2(state.lb.index + 1)).replace('{n}', pad2(state.lb.slides.length));
  }

  function openLightbox(roomIndex, index) {
    if (!lb) return;
    var slides = slidesFor(roomIndex);
    if (!slides.length) return;
    if (isNaN(index) || index < 0 || index >= slides.length) index = 0;
    state.lb = { room: roomIndex, index: index, slides: slides, lastFocus: document.activeElement };
    lb.hidden = false;
    document.body.classList.add('lb-open');
    updateLb();
    var closeBtn = $('#lb-close');
    if (closeBtn) closeBtn.focus({ preventScroll: true });
  }

  function closeLightbox() {
    if (!state.lb) return;
    var back = state.lb.lastFocus;
    state.lb = null;
    lb.hidden = true;
    lbImg.removeAttribute('src');
    document.body.classList.remove('lb-open');
    if (back && back.focus) back.focus({ preventScroll: true });
  }

  function stepLb(dir) {
    if (!state.lb) return;
    var n = state.lb.slides.length;
    state.lb.index = (state.lb.index + dir + n) % n;
    updateLb();
  }

  document.addEventListener('click', function (e) {
    var trigger = e.target.closest('[data-lb-room]');
    if (trigger) {
      openLightbox(Number(trigger.getAttribute('data-lb-room')), Number(trigger.getAttribute('data-lb-index') || 0));
    }
  });

  if (lb) {
    var lbClose = $('#lb-close');
    var lbPrev = $('#lb-prev');
    var lbNext = $('#lb-next');
    if (lbClose) lbClose.addEventListener('click', closeLightbox);
    if (lbPrev) lbPrev.addEventListener('click', function () { stepLb(-1); });
    if (lbNext) lbNext.addEventListener('click', function () { stepLb(1); });
    lb.addEventListener('click', function (e) {
      if (e.target === lb || e.target.classList.contains('lb-figure')) closeLightbox();
    });
    document.addEventListener('keydown', function (e) {
      if (state.lb) {
        if (e.key === 'Escape') { e.preventDefault(); closeLightbox(); }
        else if (e.key === 'ArrowLeft') { e.preventDefault(); stepLb(-1); }
        else if (e.key === 'ArrowRight') { e.preventDefault(); stepLb(1); }
        else if (e.key === 'Tab') {
          var f = [$('#lb-close'), $('#lb-prev'), $('#lb-next')];
          var idx = f.indexOf(document.activeElement);
          if (e.shiftKey) {
            if (idx <= 0) { e.preventDefault(); f[f.length - 1].focus(); }
          } else if (idx === f.length - 1) { e.preventDefault(); f[0].focus(); }
        }
        return;
      }
      if (state.menuOpen) {
        if (e.key === 'Escape') { e.preventDefault(); closeMenu(); }
      }
    });
  }

  /* ---------- Resize ---------- */
  var resizeTimer = null;
  window.addEventListener('resize', function () {
    clearTimeout(resizeTimer);
    resizeTimer = setTimeout(function () {
      syncInfoOpen(false);
      onScroll();
    }, 140);
  });

  /* ---------- Boot ---------- */
  setupReveal();
  syncInfoOpen(true);
  onScroll();
})();
