/** New Year homepage intro: canvas fireworks and foil confetti, then hands over to the page. */
(function () {
  'use strict';

  function initialize() {
    var MIN_INTRO_MS = 3600;
    var MAX_READY_WAIT_MS = 4300;
    var FADE_MS = 900;
    var YEAR_TURN_MS = 1600; // matches the digit roll in new-year.css
    var html = document.documentElement;
    var loader = document.getElementById('nk-ny-loader');
    if (!loader) return;
    var motion = window.matchMedia('(prefers-reduced-motion: reduce)');
    var boot = window.nikkiNewYearIntro || { startedAt: performance.now() };
    var skip = loader.querySelector('[data-nk-ny-skip]');
    var previousFocus = document.activeElement;
    var closing = false;
    var readyTimer = 0;
    var leaveTimer = 0;
    var stopShow = function () {};

    function elapsed() { return performance.now() - boot.startedAt; }
    function random(min, max) { return min + Math.random() * (max - min); }
    function pick(list) { return list[Math.floor(Math.random() * list.length)]; }

    function startShow(canvas) {
      var context = canvas.getContext && canvas.getContext('2d');
      if (!context) return function () {};
      var GOLDS = ['#ffdf8e', '#f0bf55', '#e0a93f', '#ffe9b0'];
      var ACCENTS = ['#7fd1ab', '#f2b8a0', '#fff8e6'];
      var width, height, small, frame = 0, last = performance.now(), nextRocket = 0, turned = false;
      var rockets = [], sparks = [], foil = [], stars = [];

      function resize() {
        var ratio = Math.min(window.devicePixelRatio || 1, 2);
        width = loader.clientWidth;
        height = loader.clientHeight;
        small = width < 768;
        canvas.width = width * ratio;
        canvas.height = height * ratio;
        context.setTransform(ratio, 0, 0, ratio, 0, 0);
        stars = [];
        for (var i = 0; i < (small ? 40 : 90); i++) stars.push({ x: random(0, width), y: random(0, height * .7), r: random(.4, 1.3), p: random(0, 6) });
      }
      function burst(x, y, size) {
        var color = Math.random() < .82 ? pick(GOLDS) : pick(ACCENTS);
        var count = small ? 46 : 84;
        var ring = Math.random() < .3;
        for (var i = 0; i < count; i++) {
          var angle = Math.PI * 2 * i / count + random(-.05, .05);
          var speed = size * 1.75 * (ring ? random(.92, 1) : Math.sqrt(random(.05, 1)));
          sparks.push({ x: x, y: y, vx: Math.cos(angle) * speed, vy: Math.sin(angle) * speed, age: 0, life: random(1.1, 1.9), color: Math.random() < .12 ? '#fff8e6' : color, w: random(1.2, 2.5) });
        }
      }
      function launch(x) {
        rockets.push({ x: x * width, y: height * .86, fromY: height * .86, toY: height * random(.12, .4), age: 0, life: random(.42, .62), drift: random(-24, 24) });
      }
      function confetti() {
        for (var i = 0; i < (small ? 55 : 130); i++) foil.push({ x: random(0, width), y: random(-height * .55, -10), vy: random(110, 230), sway: random(12, 40), p: random(0, 6), spin: random(3, 9), w: random(4, 8), h: random(7, 13), color: pick(GOLDS.concat(ACCENTS)) });
      }
      function draw(now) {
        frame = window.requestAnimationFrame(draw);
        var dt = Math.min((now - last) / 1000, .05);
        last = now;
        context.clearRect(0, 0, width, height);
        stars.forEach(function (s) {
          context.globalAlpha = .3 + .3 * Math.sin(now / 700 + s.p);
          context.fillStyle = '#fff8e6';
          context.fillRect(s.x, s.y, s.r, s.r);
        });
        if (!turned && elapsed() >= YEAR_TURN_MS) {
          turned = true;
          // The big moment: a chord of bursts either side of the year, plus foil.
          (small ? [[.2, .16], [.8, .2], [.5, .1]] : [[.14, .3], [.86, .28], [.3, .15], [.7, .14]]).forEach(function (at) { burst(at[0] * width, at[1] * height, Math.min(width, height) * .42); });
          confetti();
        }
        nextRocket -= dt;
        if (nextRocket <= 0 && !closing) {
          launch(Math.random() < .5 ? random(.07, .32) : random(.68, .93));
          nextRocket = small ? random(.32, .5) : random(.2, .36);
        }
        context.globalCompositeOperation = 'lighter';
        context.lineCap = 'round';
        rockets = rockets.filter(function (r) {
          r.age += dt;
          var t = Math.min(r.age / r.life, 1);
          var ease = 1 - (1 - t) * (1 - t);
          r.y = r.fromY + (r.toY - r.fromY) * ease;
          var x = r.x + r.drift * t;
          context.globalAlpha = .75;
          context.strokeStyle = '#ffe9b0';
          context.lineWidth = 1.6;
          context.beginPath();
          context.moveTo(x, r.y);
          context.lineTo(x - r.drift * .05, r.y + 34 * (1 - t) + 5);
          context.stroke();
          if (t < 1) return true;
          burst(x, r.y, Math.min(width, height) * random(.24, .4));
          return false;
        });
        sparks = sparks.filter(function (s) {
          s.age += dt;
          var drag = Math.pow(.16, dt);
          s.vx *= drag;
          s.vy = s.vy * drag + 62 * dt;
          s.x += s.vx * dt;
          s.y += s.vy * dt;
          var left = 1 - s.age / s.life;
          if (left <= 0) return false;
          context.globalAlpha = Math.min(1, left * 1.4);
          context.strokeStyle = s.color;
          context.lineWidth = s.w;
          context.beginPath();
          context.moveTo(s.x, s.y);
          context.lineTo(s.x - s.vx * .075, s.y - s.vy * .075);
          context.stroke();
          return true;
        });
        context.globalCompositeOperation = 'source-over';
        foil = foil.filter(function (f) {
          f.y += f.vy * dt;
          f.p += dt * f.spin;
          context.globalAlpha = .9;
          context.fillStyle = f.color;
          context.save();
          context.translate(f.x + Math.sin(f.p * .35) * f.sway, f.y);
          context.rotate(f.p * .4);
          context.scale(1, Math.cos(f.p));
          context.fillRect(-f.w / 2, -f.h / 2, f.w, f.h);
          context.restore();
          return f.y < height + 20;
        });
        context.globalAlpha = 1;
      }

      resize();
      window.addEventListener('resize', resize);
      launch(.18);
      launch(.82);
      nextRocket = .3;
      frame = window.requestAnimationFrame(draw);
      return function () {
        window.cancelAnimationFrame(frame);
        window.removeEventListener('resize', resize);
      };
    }

    function clearListeners() {
      window.removeEventListener('nikki:new-year-timeout', leaveNow);
      window.removeEventListener('scroll', leaveNow);
      window.removeEventListener('pagehide', leaveNow);
      document.removeEventListener('keydown', introKey);
      document.removeEventListener('focusin', focusedOutside);
      motion.removeEventListener('change', leaveNow);
      skip.removeEventListener('click', leaveNow);
    }
    function removeLoader() {
      if (!loader) return;
      window.clearTimeout(boot.failSafe);
      stopShow();
      html.classList.remove('nk-ny-intro');
      var hadFocus = loader.contains(document.activeElement);
      loader.remove();
      loader = null;
      if (hadFocus) {
        var target = previousFocus && previousFocus !== document.body && previousFocus.isConnected ? previousFocus : document.querySelector('header .logo');
        if (target) target.focus({ preventScroll: true });
      }
      delete window.nikkiNewYearIntro;
    }
    function finish(immediate) {
      if (!loader || (closing && !immediate)) return;
      closing = true;
      window.clearTimeout(readyTimer);
      window.clearTimeout(leaveTimer);
      clearListeners();
      if (immediate) { removeLoader(); return; }
      loader.classList.add('is-leaving');
      window.setTimeout(removeLoader, FADE_MS);
    }
    function leaveNow() { finish(true); }
    function introKey(event) { if (event.key === 'Escape' || event.key === 'Tab') finish(true); }
    function focusedOutside(event) { if (loader && !loader.contains(event.target)) finish(true); }
    function pageReady() {
      if (closing || !loader) return;
      window.clearTimeout(readyTimer);
      leaveTimer = window.setTimeout(function () { finish(false); }, Math.max(180, MIN_INTRO_MS - elapsed()));
    }

    if (motion.matches || !html.classList.contains('nk-ny-intro') || document.querySelector('.nv-dialog:not([hidden])')) {
      finish(true);
      return;
    }
    skip.addEventListener('click', leaveNow);
    window.addEventListener('nikki:new-year-timeout', leaveNow);
    window.addEventListener('scroll', leaveNow, { passive: true });
    window.addEventListener('pagehide', leaveNow);
    document.addEventListener('keydown', introKey);
    document.addEventListener('focusin', focusedOutside);
    motion.addEventListener('change', leaveNow);
    stopShow = startShow(loader.querySelector('.nk-ny-sky'));

    // Wait only for first-party visual assets. Never depend on window.load or trackers.
    readyTimer = window.setTimeout(function () { finish(false); }, Math.max(0, MAX_READY_WAIT_MS - elapsed()));
    var hero = document.querySelector('.hero-slide-container .slide-bg-image .slide-inner');
    var background = hero ? window.getComputedStyle(hero, '::before').backgroundImage : '';
    var imageURL = /url\(["']?([^"')]+)["']?\)/.exec(background);
    var visualReady = Promise.resolve();
    if (imageURL) {
      var firstView = new Image();
      firstView.src = imageURL[1];
      if (firstView.decode) visualReady = firstView.decode().catch(function () {});
    }
    Promise.all([visualReady, document.fonts ? document.fonts.ready : null]).then(pageReady, pageReady);
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', initialize, { once: true });
  else initialize();
}());
