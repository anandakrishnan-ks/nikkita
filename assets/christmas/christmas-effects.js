(function () {
  'use strict';

  function initialize() {
    // Only index-xmas.html loads this file. No dates, trackers or storage required.
    var MIN_INTRO_MS = 2500;
    var MAX_READY_WAIT_MS = 4200;
    var READY_GRACE_MS = 180;
    var FADE_MS = 900;
    var html = document.documentElement;
    var loader = document.getElementById('nk-xmas-loader');
    var effects = document.getElementById('nk-xmas-effects');
    var toggle = document.getElementById('nk-xmas-motion-toggle');
    if (!loader || !effects || !toggle) return;

    var motion = window.matchMedia('(prefers-reduced-motion: reduce)');
    var small = window.matchMedia('(max-width: 767px)');
    var boot = window.nikkiChristmasIntro || { startedAt: performance.now() };
    var closing = false;
    var disposed = false;
    var paused = false;
    var readyTimer = 0;
    var leaveTimer = 0;
    var removeTimer = 0;
    var revealTimer = 0;
    var previousFocus = document.activeElement;
    var skip = loader.querySelector('[data-nk-xmas-skip]');
    var main = document.querySelector('main.home-page');

    function random(min, max) { return min + Math.random() * (max - min); }
    function variable(el, name, value) { el.style.setProperty('--' + name, value); }
    function node(className) { var el = document.createElement('span'); el.className = className; return el; }

    function snow(target, count, margin) {
      var fragment = document.createDocumentFragment();
      for (var i = 0; i < count; i++) {
        var crystal = i % 4 === 0;
        var size = crystal ? random(margin ? 8 : 14, margin ? 13 : (small.matches ? 25 : 36)) : random(2, margin ? 6 : 10);
        var duration = random(margin ? 18 : (crystal ? 10 : 14), margin ? 32 : 29);
        var flake = node('nk-xmas-flake' + (crystal ? ' nk-xmas-flake--crystal' : ''));
        variable(flake, 'x', random(2, 98).toFixed(2) + '%');
        variable(flake, 'size', size.toFixed(1) + 'px');
        variable(flake, 'duration', duration.toFixed(2) + 's');
        variable(flake, 'delay', -random(0, duration).toFixed(2) + 's');
        variable(flake, 'drift', random(margin ? -6 : -55, margin ? 6 : 55).toFixed(1) + 'px');
        variable(flake, 'sway', random(margin ? 1 : 5, margin ? 4 : 18).toFixed(1) + 'px');
        variable(flake, 'sway-duration', random(2.5, 7).toFixed(2) + 's');
        variable(flake, 'sway-delay', -random(0, 14).toFixed(2) + 's');
        variable(flake, 'spin', random(8, 36).toFixed(1) + 'deg');
        variable(flake, 'opacity', random(margin ? .17 : .22, margin ? .42 : .75).toFixed(2));
        fragment.appendChild(flake);
      }
      target.appendChild(fragment);
    }

    function sparkles(target, count) {
      for (var i = 0; i < count; i++) {
        var spark = node('nk-xmas-spark');
        variable(spark, 'x', random(7, 93).toFixed(1) + '%');
        variable(spark, 'y', random(10, 90).toFixed(1) + '%');
        variable(spark, 'size', random(3, 9).toFixed(1) + 'px');
        variable(spark, 'duration', random(5, 10).toFixed(2) + 's');
        variable(spark, 'delay', -random(0, 12).toFixed(2) + 's');
        target.appendChild(spark);
      }
    }

    function gifts(target, right) {
      var colors = right ? ['gold', 'crimson', 'champagne', 'green', 'crimson'] : ['crimson', 'green', 'gold', 'champagne', 'green'];
      var count = small.matches ? 2 : 5;
      for (var i = 0; i < count; i++) {
        var gift = node('nk-xmas-gift nk-xmas-gift--' + colors[i]);
        variable(gift, 'x', small.matches ? random(12, 23).toFixed(1) + '%' : (10 + i % 3 * 25) + '%');
        variable(gift, 'size', random(small.matches ? 18 : 32, small.matches ? 27 : 63).toFixed(1) + 'px');
        variable(gift, 'duration', random(11, 19).toFixed(2) + 's');
        // Negative, staggered delays frame the very first paint with moving gifts.
        variable(gift, 'delay', -(i * 2.6 + (right ? 2.3 : 1.1)) + 's');
        variable(gift, 'drift', random(small.matches ? -4 : -13, small.matches ? 4 : 13).toFixed(1) + 'px');
        variable(gift, 'rotation', random(-22, 22).toFixed(1) + 'deg');
        variable(gift, 'turn', random(-32, 32).toFixed(1) + 'deg');
        var box = node('nk-xmas-gift-box');
        box.appendChild(node('nk-xmas-gift-ribbon'));
        box.appendChild(node('nk-xmas-gift-bow'));
        gift.appendChild(box);
        target.appendChild(gift);
      }
    }

    function buildEffects() {
      if (disposed) return;
      document.querySelectorAll('[data-nk-xmas-particles]').forEach(function (el) { el.replaceChildren(); });
      toggle.hidden = motion.matches;
      if (motion.matches) return;
      if (loader && !closing) {
        snow(loader.querySelector('.nk-xmas-snow'), small.matches ? 24 : 48, false);
        gifts(loader.querySelector('.nk-xmas-gifts--left'), false);
        gifts(loader.querySelector('.nk-xmas-gifts--right'), true);
        sparkles(loader.querySelector('.nk-xmas-sparkles'), small.matches ? 5 : 10);
      }
      effects.querySelectorAll('[data-nk-xmas-particles]').forEach(function (edge) {
        snow(edge, small.matches ? 4 : 9, true);
        sparkles(edge, 2);
      });
    }

    function clearIntroListeners() {
      window.removeEventListener('nikki:xmas-timeout', timedOut);
      window.removeEventListener('scroll', interacted);
      document.removeEventListener('keydown', introKey);
      document.removeEventListener('focusin', focusedOutside);
      if (skip) skip.removeEventListener('click', skipIntro);
    }

    function removeLoader() {
      window.clearTimeout(boot.failSafe);
      window.clearTimeout(removeTimer);
      html.classList.remove('nk-xmas-intro');
      clearIntroListeners();
      var hadFocus = loader && loader.contains(document.activeElement);
      if (loader) loader.remove();
      loader = null;
      if (hadFocus) {
        var target = previousFocus && previousFocus !== document.body && previousFocus.isConnected ? previousFocus : document.querySelector('header .logo');
        if (target) target.focus({ preventScroll: true });
      }
      delete window.nikkiChristmasIntro;
    }

    function finish(immediate) {
      if (!loader) return;
      window.clearTimeout(readyTimer);
      window.clearTimeout(leaveTimer);
      if (closing && !immediate) return;
      closing = true;
      clearIntroListeners();
      if (immediate || motion.matches) { removeLoader(); return; }
      loader.classList.add('is-leaving');
      if (main) {
        main.classList.add('nk-xmas-page-reveal');
        revealTimer = window.setTimeout(function () { main.classList.remove('nk-xmas-page-reveal'); }, FADE_MS);
      }
      removeTimer = window.setTimeout(removeLoader, FADE_MS);
    }

    function pageReady() {
      if (disposed || closing || !loader) return;
      window.clearTimeout(readyTimer);
      leaveTimer = window.setTimeout(function () { finish(false); }, Math.max(READY_GRACE_MS, MIN_INTRO_MS - (performance.now() - boot.startedAt)));
    }
    function timedOut() { finish(true); }
    function skipIntro() { finish(true); }
    function interacted() { finish(true); }
    function introKey(event) { if (event.key === 'Escape' || event.key === 'Tab') finish(true); }
    function focusedOutside(event) { if (loader && !loader.contains(event.target)) finish(true); }
    function visibilityChanged() { html.classList.toggle('nk-xmas-suspended', document.hidden); }
    function updateMotion() {
      if (motion.matches) finish(true);
      buildEffects();
    }
    function toggleMotion() {
      paused = !paused;
      html.classList.toggle('nk-xmas-paused', paused);
      toggle.setAttribute('aria-pressed', String(paused));
      toggle.querySelector('[data-nk-xmas-motion-label]').textContent = paused ? 'Resume festive effects' : 'Pause festive effects';
    }
    function pageShown() { visibilityChanged(); }
    function pageHidden(event) {
      finish(true);
      if (event.persisted) { html.classList.add('nk-xmas-suspended'); return; }
      disposed = true;
      window.clearTimeout(revealTimer);
      if (main) main.classList.remove('nk-xmas-page-reveal');
      motion.removeEventListener('change', updateMotion);
      small.removeEventListener('change', buildEffects);
      document.removeEventListener('visibilitychange', visibilityChanged);
      toggle.removeEventListener('click', toggleMotion);
      window.removeEventListener('pageshow', pageShown);
      window.removeEventListener('pagehide', pageHidden);
    }

    toggle.addEventListener('click', toggleMotion);
    motion.addEventListener('change', updateMotion);
    small.addEventListener('change', buildEffects);
    document.addEventListener('visibilitychange', visibilityChanged);
    window.addEventListener('pageshow', pageShown);
    window.addEventListener('pagehide', pageHidden);
    visibilityChanged();
    buildEffects();

    if (motion.matches || !html.classList.contains('nk-xmas-intro') || document.querySelector('.nv-dialog:not([hidden])')) {
      finish(true);
      return;
    }
    skip.addEventListener('click', skipIntro);
    window.addEventListener('nikki:xmas-timeout', timedOut);
    window.addEventListener('scroll', interacted, { passive: true });
    document.addEventListener('keydown', introKey);
    document.addEventListener('focusin', focusedOutside);
    // Wait only for first-party visual assets. Never depend on window.load or trackers.
    readyTimer = window.setTimeout(function () { finish(false); }, Math.max(0, MAX_READY_WAIT_MS - (performance.now() - boot.startedAt)));
    var hero = document.querySelector('.hero-slide-container .slide-bg-image .slide-inner');
    var background = hero ? window.getComputedStyle(hero, '::before').backgroundImage : '';
    var imageURL = /url\(["']?([^"')]+)["']?\)/.exec(background);
    var visualReady = Promise.resolve();
    if (imageURL) {
      var firstView = new Image();
      firstView.src = imageURL[1];
      if (firstView.decode) visualReady = firstView.decode().catch(function () {});
    }
    var fontsReady = document.fonts ? document.fonts.ready : Promise.resolve();
    Promise.all([visualReady, fontsReady]).then(pageReady).catch(pageReady);
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initialize, { once: true });
  } else {
    initialize();
  }
}());
