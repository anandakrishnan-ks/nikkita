(function () {
  'use strict';

  // Seasonal controls. Dates are inclusive, in India Standard Time.
  var ENABLE_DIWALI_THEME = true;
  var DIWALI_WINDOW = { start: '2026-11-05', end: '2026-11-12', timeZone: 'Asia/Kolkata' };
  var FREQUENCY = 'session'; // 'session' or 'page'; affects the greeting only.
  var SESSION_KEY = 'nk_diwali_seen_2026';
  var DEFER_COOKIE_BANNER = true; // false keeps the independent banner above the greeting.
  var FESTIVE_TOUCHES = { pageEdition: true, heroLights: true, headerHairline: true, ctaGlow: true };
  var DURATION = 6800;
  var REDUCED_DURATION = 3000;
  var BANNER_GREETING_DURATION = 8000; // Milliseconds after the opening finishes.
  var GOLD = '#d3b184';
  var FIREWORK_COLORS = [
    { ink: '#c08018', rgb: '192, 128, 24' },
    { ink: '#d43e76', rgb: '212, 62, 118' },
    { ink: '#8150c7', rgb: '129, 80, 199' },
    { ink: '#087f8c', rgb: '8, 127, 140' },
    { ink: '#3178c6', rgb: '49, 120, 198' },
    { ink: '#df6834', rgb: '223, 104, 52' }
  ];

  var dateParts = new Intl.DateTimeFormat('en', {
    timeZone: DIWALI_WINDOW.timeZone, year: 'numeric', month: '2-digit', day: '2-digit'
  }).formatToParts(new Date());
  var year = '', month = '', day = '';
  for (var d = 0; d < dateParts.length; d++) {
    if (dateParts[d].type === 'year') year = dateParts[d].value;
    if (dateParts[d].type === 'month') month = dateParts[d].value;
    if (dateParts[d].type === 'day') day = dateParts[d].value;
  }
  var today = year + '-' + month + '-' + day;
  if (!ENABLE_DIWALI_THEME || today < DIWALI_WINDOW.start || today > DIWALI_WINDOW.end) return;

  var motion = window.matchMedia('(prefers-reduced-motion: reduce)');
  var root, canvas, context, skip, previousFocus;
  var frame = 0, finishTimer = 0, endTimer = 0, bootFrame = 0;
  var closing = false, startedAt = 0, pausedAt = 0, lastFrame = 0;
  var width = 0, height = 0, cursor = 0, particles = null, bursts = null;
  var mobile = false, burstLimit = 0, poolSize = 0, duration = 0;
  var bannerGreeting = null, bannerTimer = 0, bannerRemovalTimer = 0;

  // Presentation only: never change consent, the banner's hidden attribute or
  // shared handlers. Decide before the first greeting paint to avoid a flash.
  if (DEFER_COOKIE_BANNER && !alreadySeen()) document.documentElement.classList.add('nk-diwali-cookie-deferred');

  function alreadySeen() {
    try { return FREQUENCY === 'session' && sessionStorage.getItem(SESSION_KEY) === 'true'; }
    catch (_) { return false; }
  }

  function addHeroLights() {
    var hero = document.querySelector('.hero-slide-container');
    if (!FESTIVE_TOUCHES.heroLights || !hero || motion.matches || hero.querySelector('.nk-diwali-hero-lights')) return;
    var layer = document.createElement('div');
    layer.className = 'nk-diwali-hero-lights';
    layer.setAttribute('aria-hidden', 'true');
    var positions = [8, 23, 37, 54, 69, 83, 94];
    for (var i = 0; i < positions.length; i++) {
      var light = document.createElement('span');
      light.className = 'nk-diwali-light';
      light.style.setProperty('--nk-diwali-x', positions[i] + '%');
      light.style.setProperty('--nk-diwali-size', (i % 3 + 3) + 'px');
      light.style.setProperty('--nk-diwali-duration', (20 + i * 2) + 's');
      light.style.setProperty('--nk-diwali-delay', (-i * 4) + 's');
      layer.appendChild(light);
    }
    hero.appendChild(layer);
  }

  function addPageEdition() {
    if (!FESTIVE_TOUCHES.pageEdition || motion.matches || document.body.classList.contains('nk-diwali-page-edition')) return;
    document.body.classList.add('nk-diwali-page-edition');
    var hero = document.querySelector('.hero-slide-container');
    if (hero) {
      var greeting = document.createElement('div');
      greeting.className = 'nk-diwali-page-greeting';
      greeting.innerHTML = '<svg class="nk-diwali-page-emblem" viewBox="0 0 240 200" fill="none" aria-hidden="true" focusable="false">' +
        '<path d="M26 193V105a94 94 0 0 1 188 0v88M38 193V105a82 82 0 0 1 164 0v88" stroke="currentColor" stroke-width=".7" opacity=".65"/>' +
        '<path d="M69 137c26-10 76-10 102 0-15 37-87 37-102 0ZM90 170h60" stroke="currentColor" stroke-width="1.4"/>' +
        '<ellipse class="nk-diwali-icon-glow" cx="120" cy="104" rx="14" ry="24" fill="currentColor"/>' +
        '<path class="nk-diwali-icon-flame" d="M120 127c-21-15-4-36 1-51-2 22 23 35-1 51Z" fill="currentColor" stroke="currentColor" stroke-width="1"/>' +
        '<path d="M120 28v15m-7-7h14M55 87l-5-9m135 9 5-9M62 191h116" stroke="currentColor" stroke-width=".8" opacity=".7"/></svg>' +
        '<div class="nk-diwali-page-message"><h2 class="nk-diwali-page-title">Happy Diwali</h2>' +
        '<p class="nk-diwali-page-wish">Light, prosperity &amp; new beginnings.</p></div>';
      hero.appendChild(greeting);
      bannerGreeting = greeting;
    }
  }

  function startBannerTimer() {
    if (!bannerGreeting || bannerTimer || bannerRemovalTimer) return;
    bannerTimer = window.setTimeout(function () {
      bannerTimer = 0;
      if (!bannerGreeting) return;
      bannerGreeting.classList.add('nk-diwali-page-leaving');
      bannerRemovalTimer = window.setTimeout(function () {
        bannerRemovalTimer = 0;
        if (bannerGreeting) bannerGreeting.remove();
        bannerGreeting = null;
      }, 450);
    }, BANNER_GREETING_DURATION);
  }

  function addPageAccents() {
    addPageEdition();
    addHeroLights();
    var header = document.querySelector('header.header-wrap');
    if (FESTIVE_TOUCHES.headerHairline && header && !header.querySelector('.nk-diwali-header-line')) {
      if (getComputedStyle(header).position === 'static') header.classList.add('nk-diwali-relative');
      var line = document.createElement('span');
      line.className = 'nk-diwali-header-line';
      line.setAttribute('aria-hidden', 'true');
      header.appendChild(line);
    }
    if (FESTIVE_TOUCHES.ctaGlow) {
      document.querySelectorAll('.hero-slide-container .theme-btn').forEach(function (button) { button.classList.add('nk-diwali-cta'); });
    }
  }

  function cookieUI(target) {
    return target && target.closest && target.closest('#nikki-visitors .nv-cookie, #nv-preferences-dialog');
  }

  function cookiePreferencesOpen() {
    return document.querySelector('#nv-preferences-dialog:not([hidden])');
  }

  function releaseCookieBanner() { document.documentElement.classList.remove('nk-diwali-cookie-deferred'); }

  function resize() {
    width = window.innerWidth;
    height = window.innerHeight;
    var ratio = Math.min(window.devicePixelRatio || 1, 2);
    canvas.width = Math.round(width * ratio);
    canvas.height = Math.round(height * ratio);
    context.setTransform(ratio, 0, 0, ratio, 0, 0);
    context.lineCap = 'round';
    for (var i = 0; i < bursts.length; i++) {
      var burst = bursts[i];
      burst.x = burst.nx * width;
      burst.y = burst.ny * height;
      burst.radius = burst.large ? Math.min(width * .43, height * .42, 360) : Math.min(mobile ? 95 : 155, width * .27);
      burst.flashRadius = burst.large ? burst.radius * .8 : 95;
      var flash = context.createRadialGradient(burst.x, burst.y, 0, burst.x, burst.y, burst.flashRadius);
      var glow = FIREWORK_COLORS[burst.color].rgb;
      flash.addColorStop(0, 'rgba(' + glow + ', .22)');
      flash.addColorStop(.3, 'rgba(' + glow + ', .1)');
      flash.addColorStop(1, 'rgba(' + glow + ', 0)');
      burst.flash = flash;
    }
  }

  // Objects are allocated once. The animation loop reuses this fixed-size pool.
  function particle(x, y, vx, vy, life, size, large, tone, color) {
    var p = particles[cursor];
    cursor = (cursor + 1) % poolSize;
    p.x = x; p.y = y; p.vx = vx; p.vy = vy;
    p.age = 0; p.life = life; p.size = size;
    p.large = !!large; p.tone = tone || 0; p.color = color || 0;
  }

  function explode(burst, crackle) {
    var count = crackle ? (mobile ? 4 : 8) : burstLimit - (mobile ? 4 : 8);
    var radius = burst.radius;
    for (var i = 0; i < count; i++) {
      var angle = Math.random() * Math.PI * 2;
      var speed = (crackle ? .25 : .45 + Math.random() * .55) * radius;
      var x = burst.x + (crackle ? (Math.random() - .5) * radius : 0);
      var y = burst.y + (crackle ? (Math.random() - .5) * radius : 0);
      particle(x, y, Math.cos(angle) * speed, Math.sin(angle) * speed,
        crackle ? .25 + Math.random() * .2 : 1.1 + Math.random() * .65,
        crackle ? 1 : .65 + Math.random() * .6, false, 0, i % 5 === 0 ? 0 : burst.color);
    }
  }

  function explodeLargeBurst(burst) {
    // One chrysanthemum burst: two depth layers and a fine inner corona.
    // Reuse the pool; no images, extra canvases or allocations per frame.
    var count = mobile ? 144 : 288;
    for (var i = 0; i < count; i++) {
      var layer = i % 3;
      var angle = i * 2.39996323 + (Math.random() - .5) * .025;
      var speed = burst.radius * (layer === 0 ? 1.15 : layer === 1 ? .87 : .55) * (.72 + Math.random() * .4);
      particle(burst.x, burst.y, Math.cos(angle) * speed, Math.sin(angle) * speed,
        1.6 + Math.random() * .7, layer === 2 ? .9 : 1.4, true, layer, i % FIREWORK_COLORS.length);
    }
  }

  function draw(now) {
    if (!root || closing || document.hidden) return;
    var elapsed = (now - startedAt) / 1000;
    var dt = Math.min((now - lastFrame) / 1000, .04);
    lastFrame = now;
    context.clearRect(0, 0, width, height);
    // Source-over retains saturated colours against the brand's light beige.
    context.globalCompositeOperation = 'source-over';
    context.fillStyle = GOLD;
    for (var i = 0; i < bursts.length; i++) {
      var burst = bursts[i];
      context.strokeStyle = FIREWORK_COLORS[burst.color].ink;
      var flight = (elapsed - burst.at) / burst.flight;
      if (flight >= 0 && flight < 1) {
        var progress = 1 - (1 - flight) * (1 - flight);
        var rocketX = width * burst.from + (burst.x - width * burst.from) * progress;
        var rocketY = height * .94 + (burst.y - height * .94) * progress;
        context.globalAlpha = Math.sin(flight * Math.PI) * .7;
        context.lineWidth = burst.large ? 1.5 : .8;
        context.beginPath();
        context.moveTo(rocketX, rocketY + (burst.large ? 38 : 16));
        context.lineTo(rocketX, rocketY);
        context.stroke();
      }
      if (flight >= 1 && !burst.done) {
        burst.done = true;
        if (burst.large) { root.classList.add('nk-diwali-burst'); explodeLargeBurst(burst); }
        else explode(burst, false);
      }
      var sinceBurst = elapsed - burst.at - burst.flight;
      var glowDuration = burst.large ? .75 : .22;
      if (sinceBurst >= 0 && sinceBurst < glowDuration) {
        context.globalAlpha = Math.sin(Math.PI * sinceBurst / glowDuration);
        context.fillStyle = burst.flash;
        context.fillRect(burst.x - burst.flashRadius, burst.y - burst.flashRadius, burst.flashRadius * 2, burst.flashRadius * 2);
        context.fillStyle = GOLD;
      }
      if (burst.large && sinceBurst > 0 && sinceBurst < 1.1) {
        var ring = 1 - Math.pow(1 - sinceBurst / 1.1, 3);
        context.globalAlpha = (1 - sinceBurst / 1.1) * .22;
        context.lineWidth = .7;
        context.beginPath();
        context.arc(burst.x, burst.y, burst.radius * ring, 0, Math.PI * 2);
        context.stroke();
      }
      if (!burst.large && burst.done && !burst.crackled && sinceBurst > .9) {
        burst.crackled = true;
        if (i % 2 === 0) explode(burst, true);
      }
    }
    for (var j = 0; j < poolSize; j++) {
      var p = particles[j];
      if (p.age >= p.life) continue;
      p.age += dt;
      p.vx *= 1 - dt * .55;
      p.vy += (p.large ? 22 + p.tone * 5 : 27) * dt;
      p.x += p.vx * dt;
      p.y += p.vy * dt;
      context.globalAlpha = Math.max(0, 1 - p.age / p.life) * (p.large ? .95 : .8);
      context.strokeStyle = FIREWORK_COLORS[p.color].ink;
      context.lineWidth = p.size;
      context.beginPath();
      var tail = p.large ? (p.tone === 0 ? .2 : .13) : .055;
      context.moveTo(p.x - p.vx * tail, p.y - p.vy * tail);
      context.lineTo(p.x, p.y);
      context.stroke();
      if (p.large && p.tone === 0 && p.age > .65) {
        context.globalAlpha *= .55 + Math.sin(p.age * 8 + j) * .35;
        context.fillStyle = FIREWORK_COLORS[p.color].ink;
        context.fillRect(p.x - 1, p.y - 1, 2, 2);
      }
    }
    context.globalAlpha = 1;
    frame = window.requestAnimationFrame(draw);
  }

  function beginCanvas() {
    canvas = document.createElement('canvas');
    canvas.className = 'nk-diwali-canvas';
    canvas.setAttribute('aria-hidden', 'true');
    root.prepend(canvas);
    context = canvas.getContext('2d');
    if (!context) { canvas.remove(); canvas = null; return; }
    mobile = window.innerWidth <= 767;
    burstLimit = mobile ? 60 : 120;
    poolSize = mobile ? 360 : 720;
    particles = new Array(poolSize);
    for (var i = 0; i < poolSize; i++) {
      particles[i] = { x: 0, y: 0, vx: 0, vy: 0, age: 1, life: 0, size: 0, large: false, tone: 0, color: 0 };
    }
    // Lead with the large burst, before the greeting fades in at two seconds.
    var xs = [.5, .18, .79, .34, .84];
    var ys = [.36, .2, .28, .15, .17];
    var ats = [.15, 1.25, 2, 3.05, 4];
    bursts = new Array(5);
    for (var b = 0; b < 5; b++) {
      var large = b === 0;
      bursts[b] = { nx: xs[b] + (large ? 0 : (Math.random() - .5) * .06), ny: ys[b], from: large ? .5 : .25 + Math.random() * .5,
        at: ats[b], flight: large ? .65 : .55 + Math.random() * .12, large: large, color: large ? 0 : b,
        done: false, crackled: false, x: 0, y: 0, radius: 0, flashRadius: 0, flash: null };
    }
    resize();
    window.addEventListener('resize', resize);
    frame = window.requestAnimationFrame(draw);
  }

  function releaseListeners() {
    if (root) root.removeEventListener('click', overlayClick);
    window.removeEventListener('resize', resize);
    document.removeEventListener('visibilitychange', visibility);
    document.removeEventListener('keydown', keyboard, true);
    document.removeEventListener('focusin', focusBoundary);
    window.removeEventListener('pagehide', pageHide);
    motion.removeEventListener('change', motionChanged);
  }

  function finish(restoreFocus) {
    if (!root) return;
    var ownedFocus = root.contains(document.activeElement) || document.activeElement === document.body;
    root.remove();
    root = null;
    canvas = null; context = null; particles = null; bursts = null;
    document.documentElement.classList.remove('nk-diwali-scroll-locked');
    releaseCookieBanner();
    startBannerTimer();
    if (restoreFocus && ownedFocus && !cookiePreferencesOpen() && previousFocus && previousFocus.isConnected && previousFocus.getClientRects().length) {
      previousFocus.focus({ preventScroll: true });
    }
    skip = null;
    previousFocus = null;
  }

  function dismiss(immediate, restoreFocus) {
    if (!root) return;
    if (closing) {
      if (immediate) { window.clearTimeout(finishTimer); finish(restoreFocus); }
      return;
    }
    closing = true;
    window.cancelAnimationFrame(frame);
    window.cancelAnimationFrame(bootFrame);
    window.clearTimeout(endTimer);
    releaseListeners();
    root.classList.add('nk-diwali-closing');
    if (immediate) finish(restoreFocus);
    else finishTimer = window.setTimeout(function () { finish(restoreFocus); }, motion.matches ? 180 : 400);
  }

  function overlayClick(event) {
    if (cookieUI(event.target)) return;
    if (event.target === root || event.target === canvas || event.target.closest('.nk-diwali-skip') === skip) dismiss(false, true);
  }

  function keyboard(event) {
    // Cookie controls own their keys. In particular, Escape inside preferences
    // closes only that dialog, and its Tab handling remains entirely shared.
    if (cookieUI(event.target) || cookieUI(document.activeElement) || cookiePreferencesOpen()) return;
    if (event.key === 'Escape') { event.preventDefault(); event.stopImmediatePropagation(); dismiss(false, true); }
    if (event.key !== 'Tab') return;
    var candidates = [skip];
    document.querySelectorAll('#nikki-visitors .nv-cookie button, #nikki-visitors .nv-cookie a').forEach(function (item) {
      if (!item.disabled && item.getClientRects().length && getComputedStyle(item).visibility !== 'hidden') candidates.push(item);
    });
    var current = candidates.indexOf(document.activeElement);
    var next = (current + (event.shiftKey ? -1 : 1) + candidates.length) % candidates.length;
    event.preventDefault();
    candidates[next].focus({ preventScroll: true });
  }

  function focusBoundary(event) {
    if (root && !closing && !cookiePreferencesOpen() && !root.contains(event.target) && !cookieUI(event.target)) skip.focus({ preventScroll: true });
  }

  function visibility() {
    if (!root || closing) return;
    var now = performance.now();
    if (document.hidden) {
      pausedAt = now;
      window.cancelAnimationFrame(frame);
      window.clearTimeout(endTimer);
      root.classList.add('nk-diwali-paused');
    } else if (pausedAt) {
      startedAt += now - pausedAt;
      lastFrame = now;
      pausedAt = 0;
      root.classList.remove('nk-diwali-paused');
      endTimer = window.setTimeout(autoDismiss, Math.max(0, duration - (now - startedAt)));
      if (canvas) frame = window.requestAnimationFrame(draw);
    }
  }

  function autoDismiss() { dismiss(false, true); }
  function pageHide() {
    window.clearTimeout(bannerTimer);
    window.clearTimeout(bannerRemovalTimer);
    if (bannerGreeting) bannerGreeting.remove();
    bannerGreeting = null;
    dismiss(true, false);
  }
  function motionChanged() {
    if (!motion.matches) return;
    var lights = document.querySelector('.nk-diwali-hero-lights');
    if (lights) lights.remove();
    dismiss(true, true);
  }

  function start() {
    addPageAccents();
    if (alreadySeen() || document.querySelector('.nv-dialog:not([hidden]):not(#nv-preferences-dialog)')) { releaseCookieBanner(); startBannerTimer(); return; }
    if (document.hidden) { document.addEventListener('visibilitychange', visibleStart); return; }
    previousFocus = document.activeElement;
    root = document.createElement('section');
    root.className = 'nk-diwali-overlay' + (motion.matches ? ' nk-diwali-reduced' : '');
    root.setAttribute('role', 'dialog');
    root.setAttribute('aria-label', 'Diwali greeting');
    // Cookie UI remains an independent focus/event boundary above this greeting.
    root.innerHTML = '<button class="nk-diwali-skip" type="button" aria-label="Skip Diwali greeting">Skip</button>' +
      '<div class="nk-diwali-greeting"><img class="nk-diwali-logo" src="/assets/images/brand/logo-600.webp" width="600" height="208" alt="Nikki Advisory" decoding="async">' +
      '<h2 class="nk-diwali-heading">Happy Diwali</h2><span class="nk-diwali-divider" aria-hidden="true"></span>' +
      '<p class="nk-diwali-wish">Wishing you a year of clarity, prosperity and light.</p></div>' +
      '<div class="nk-diwali-lamp" aria-hidden="true"><svg viewBox="0 0 96 80" fill="none" stroke="currentColor" stroke-width="1.2">' +
      '<path d="M20 46C31 61 65 61 76 46M20 46C35 41 61 41 76 46M28 51C33 66 63 66 68 51M40 68h16"/>' +
      '<path class="nk-diwali-flame" d="M48 42C36 34 44 22 49 13C48 25 61 32 48 42Z" fill="#ead7b7" stroke="#d3b184"/></svg></div>';
    document.body.appendChild(root);
    document.documentElement.classList.add('nk-diwali-scroll-locked');
    skip = root.querySelector('.nk-diwali-skip');
    root.addEventListener('click', overlayClick);
    document.addEventListener('keydown', keyboard, true);
    document.addEventListener('focusin', focusBoundary);
    document.addEventListener('visibilitychange', visibility);
    window.addEventListener('pagehide', pageHide);
    motion.addEventListener('change', motionChanged);
    try { if (FREQUENCY === 'session') sessionStorage.setItem(SESSION_KEY, 'true'); } catch (_) { /* No storage: one greeting on this page. */ }
    duration = motion.matches ? REDUCED_DURATION : DURATION;
    startedAt = lastFrame = performance.now();
    // The next paint transitions from the normal page to the fixed overlay.
    bootFrame = window.requestAnimationFrame(function () {
      bootFrame = window.requestAnimationFrame(function () {
        if (!root) return;
        root.classList.add('nk-diwali-visible');
        if (!cookieUI(document.activeElement) && !cookiePreferencesOpen()) skip.focus({ preventScroll: true });
        if (!motion.matches) beginCanvas();
      });
    });
    endTimer = window.setTimeout(autoDismiss, duration);
  }

  function visibleStart() {
    if (document.hidden) return;
    document.removeEventListener('visibilitychange', visibleStart);
    start();
  }

  function afterPaint() {
    window.requestAnimationFrame(function () {
      window.requestAnimationFrame(function () {
        if ('requestIdleCallback' in window) window.requestIdleCallback(start, { timeout: 700 });
        else window.setTimeout(start, 0);
      });
    });
  }
  if (document.readyState === 'complete') afterPaint();
  else window.addEventListener('load', afterPaint, { once: true });
})();
