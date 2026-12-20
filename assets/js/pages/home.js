(function () {
  "use strict";

  var reducedMotion =
    window.matchMedia &&
    window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  function initHomeReveals() {
    if (reducedMotion || !("IntersectionObserver" in window)) return;
    document.documentElement.classList.add("js-home-reveal");
    var items = document.querySelectorAll(".home-page [data-home-reveal]");
    if (!items.length) return;

    var observer = new IntersectionObserver(
      function (entries) {
        entries.forEach(function (entry) {
          if (!entry.isIntersecting) return;
          entry.target.classList.add("is-visible");
          observer.unobserve(entry.target);
        });
      },
      { rootMargin: "0px 0px -8%", threshold: 0.12 }
    );

    items.forEach(function (item) {
      observer.observe(item);
    });
  }

  function initHomeInsights() {
    var section = document.querySelector("[data-home-insights]");
    if (!section) return;
    var track = section.querySelector(".home-insights-grid");
    var cards = Array.prototype.slice.call(track.querySelectorAll(".home-insight-card"));
    var controls = section.querySelector(".home-insights-nav");
    var previous = section.querySelector("[data-insights-previous]");
    var next = section.querySelector("[data-insights-next]");
    var status = section.querySelector("[data-insights-status]");
    var motion = window.matchMedia("(prefers-reduced-motion: reduce)");
    var frame = 0;
    var observer;

    function sync() {
      frame = 0;
      var maximum = track.scrollWidth - track.clientWidth;
      previous.disabled = track.scrollLeft <= 2;
      next.disabled = track.scrollLeft >= maximum - 2;
      controls.hidden = maximum <= 2;
      var bounds = track.getBoundingClientRect();
      var visible = cards.map(function (card, index) {
        var rect = card.getBoundingClientRect();
        return rect.left >= bounds.left - 2 && rect.right <= bounds.right + 2 ? index + 1 : 0;
      }).filter(Boolean);
      if (visible.length) {
        var message = "Showing blog posts " + visible[0] + (visible.length > 1 ? "–" + visible[visible.length - 1] : "") + " of " + cards.length + ".";
        if (status.textContent !== message) status.textContent = message;
      }
    }

    function scheduleSync() {
      if (!frame) frame = window.requestAnimationFrame(sync);
    }

    function move(direction) {
      if (cards.length < 2) return;
      var stride = cards[1].offsetLeft - cards[0].offsetLeft;
      var index = Math.round(track.scrollLeft / stride);
      track.scrollTo({
        left: Math.max(0, index + direction) * stride,
        behavior: motion.matches ? "instant" : "smooth"
      });
    }

    function goPrevious() { move(-1); }
    function goNext() { move(1); }
    function keyboard(event) {
      if (event.target !== track) return;
      if (event.key === "ArrowLeft" || event.key === "ArrowRight") {
        event.preventDefault();
        move(event.key === "ArrowLeft" ? -1 : 1);
      } else if (event.key === "Home" || event.key === "End") {
        event.preventDefault();
        track.scrollTo({ left: event.key === "Home" ? 0 : track.scrollWidth, behavior: "instant" });
      }
    }

    previous.addEventListener("click", goPrevious);
    next.addEventListener("click", goNext);
    track.addEventListener("scroll", scheduleSync, { passive: true });
    track.addEventListener("keydown", keyboard);
    window.addEventListener("resize", scheduleSync, { passive: true });
    if ("ResizeObserver" in window) {
      observer = new ResizeObserver(scheduleSync);
      observer.observe(track);
    }
    window.addEventListener("pageshow", scheduleSync);
    window.addEventListener("pagehide", function cleanup(event) {
      if (event.persisted) return;
      if (frame) window.cancelAnimationFrame(frame);
      if (observer) observer.disconnect();
      previous.removeEventListener("click", goPrevious);
      next.removeEventListener("click", goNext);
      track.removeEventListener("scroll", scheduleSync);
      track.removeEventListener("keydown", keyboard);
      window.removeEventListener("resize", scheduleSync);
      window.removeEventListener("pageshow", scheduleSync);
      window.removeEventListener("pagehide", cleanup);
    });
    sync();
  }

  function initRegulatoryMarquee() {
    var section = document.querySelector("[data-home-regulatory-marquee]");
    if (!section) return;

    var viewport = section.querySelector(".home-regulatory-viewport");
    var headlines = viewport.querySelector(".home-regulatory-list");
    var toggle = section.querySelector(".home-regulatory-toggle");
    var motion = window.matchMedia("(prefers-reduced-motion: reduce)");
    var repeat = headlines.cloneNode(true);
    repeat.hidden = true;
    repeat.setAttribute("aria-hidden", "true");
    repeat.querySelectorAll("a").forEach(function (link) { link.tabIndex = -1; });
    headlines.after(repeat);

    var visible = !("IntersectionObserver" in window);
    var hovered = false;
    var touching = false;
    var touchResume;
    var paused = false;
    var loopWidth = 0;
    var position = 0;
    var frame = 0;
    var lastTime = 0;

    function advance(time) {
      if (lastTime) {
        position = (position + Math.min(time - lastTime, 50) * 0.035) % loopWidth;
        viewport.scrollLeft = position;
      }
      lastTime = time;
      frame = window.requestAnimationFrame(advance);
    }

    function sync() {
      section.classList.toggle("is-marquee", !motion.matches);
      loopWidth = motion.matches ? 0 : headlines.getBoundingClientRect().width;
      var canScroll = loopWidth > viewport.clientWidth;
      repeat.hidden = !canScroll;
      toggle.hidden = !canScroll;
      var shouldRun = canScroll && visible && !document.hidden && !paused &&
        !hovered && !touching && !viewport.matches(":focus-within");

      if (shouldRun && !frame) {
        position = viewport.scrollLeft;
        lastTime = 0;
        frame = window.requestAnimationFrame(advance);
      } else if (!shouldRun && frame) {
        window.cancelAnimationFrame(frame);
        frame = 0;
      }
    }

    toggle.addEventListener("click", function () {
      paused = !paused;
      toggle.classList.toggle("is-paused", paused);
      toggle.setAttribute("aria-label", (paused ? "Resume" : "Pause") + " regulatory updates");
      sync();
    });
    viewport.addEventListener("pointerenter", function (event) {
      hovered = event.pointerType === "mouse" || event.pointerType === "pen";
      sync();
    });
    viewport.addEventListener("pointerleave", function () {
      hovered = false;
      sync();
    });
    function updateTouch(event) {
      window.clearTimeout(touchResume);
      if (event.targetTouches.length) {
        touching = true;
        sync();
        return;
      }
      // Wait for native swipe momentum before advancing again.
      touchResume = window.setTimeout(function () {
        touching = false;
        sync();
      }, 700);
    }
    ["touchstart", "touchend", "touchcancel"].forEach(function (name) {
      viewport.addEventListener(name, updateTouch, { passive: true });
    });
    viewport.addEventListener("focusin", sync);
    viewport.addEventListener("focusout", function () { queueMicrotask(sync); });
    motion.addEventListener("change", sync);
    document.addEventListener("visibilitychange", sync);

    if ("ResizeObserver" in window) {
      var sizeObserver = new ResizeObserver(sync);
      sizeObserver.observe(viewport);
      sizeObserver.observe(headlines);
    } else {
      window.addEventListener("resize", sync);
    }
    if ("IntersectionObserver" in window) {
      var visibilityObserver = new IntersectionObserver(function (entries) {
        visible = entries[0].isIntersecting;
        sync();
      });
      visibilityObserver.observe(viewport);
    }
    sync();
  }

  // FAQ: one-open accordion, sidebar index and a light parallax on the sticky panel.
  // Without this script every answer stays visible, which is also what the FAQPage schema reads.
  function initHomeFaq() {
    var section = document.querySelector("[data-home-faq]");
    if (!section) return;
    var items = Array.prototype.slice.call(section.querySelectorAll("[data-faq-item]"));
    if (!items.length) return;
    var links = Array.prototype.slice.call(section.querySelectorAll("[data-faq-link]"));
    var motion = window.matchMedia("(prefers-reduced-motion: reduce)");

    function setOpen(item, open) {
      item.classList.toggle("is-open", open);
      item.querySelector(".home-faq-trigger").setAttribute("aria-expanded", open ? "true" : "false");
    }
    function markActive(index) {
      links.forEach(function (link, i) {
        link.classList.toggle("is-active", i === index);
        if (i === index) link.setAttribute("aria-current", "true");
        else link.removeAttribute("aria-current");
      });
    }
    function openOnly(target) {
      items.forEach(function (item) { setOpen(item, item === target); });
      markActive(items.indexOf(target));
    }

    section.classList.add("home-faq-enhanced");
    var hashed = location.hash && document.getElementById(location.hash.slice(1));
    openOnly(items.indexOf(hashed) > -1 ? hashed : items[0]);

    items.forEach(function (item) {
      item.querySelector(".home-faq-trigger").addEventListener("click", function () {
        if (item.classList.contains("is-open")) {
          setOpen(item, false);
          markActive(-1);
        } else {
          openOnly(item);
        }
      });
    });

    links.forEach(function (link) {
      link.addEventListener("click", function (event) {
        var target = document.getElementById(link.getAttribute("href").slice(1));
        if (!target) return;
        event.preventDefault();
        // Let an answer above the target finish collapsing first, or the scroll lands short.
        var shifting = !motion.matches && items.some(function (item) {
          return item !== target && item.classList.contains("is-open") &&
            (item.compareDocumentPosition(target) & Node.DOCUMENT_POSITION_FOLLOWING);
        });
        openOnly(target);
        target.querySelector(".home-faq-trigger").focus({ preventScroll: true });
        window.setTimeout(function () {
          target.scrollIntoView({ behavior: motion.matches ? "auto" : "smooth", block: "start" });
        }, shifting ? 580 : 0);
      });
    });

    if (motion.matches) return;
    var media = section.querySelector("[data-faq-parallax]");
    var rings = Array.prototype.slice.call(section.querySelectorAll("[data-faq-depth]"));
    var wide = window.matchMedia("(min-width: 992px)");
    var visible = !("IntersectionObserver" in window);
    var frame = 0;

    function update() {
      frame = 0;
      if (!visible) return;
      var rect = section.getBoundingClientRect();
      var viewport = window.innerHeight || document.documentElement.clientHeight;
      var centred = (viewport - rect.top) / (viewport + rect.height) - 0.5;
      if (media) media.style.setProperty("--faq-shift", (wide.matches ? centred * -70 : 0).toFixed(1) + "px");
      rings.forEach(function (ring) {
        var depth = parseFloat(ring.getAttribute("data-faq-depth")) || 0;
        ring.style.transform = "translate3d(0," + (centred * depth * 600).toFixed(1) + "px,0)";
      });
    }
    function request() {
      if (!frame) frame = window.requestAnimationFrame(update);
    }
    if ("IntersectionObserver" in window) {
      new IntersectionObserver(function (entries) {
        visible = entries[0].isIntersecting;
        request();
      }).observe(section);
    }
    window.addEventListener("scroll", request, { passive: true });
    window.addEventListener("resize", request);
    request();
  }

  function initialize() {
    initHomeReveals();
    initHomeInsights();
    initRegulatoryMarquee();
    initHomeFaq();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", initialize);
  } else {
    initialize();
  }
})();
