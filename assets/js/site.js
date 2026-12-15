/**
 * Nikki Advisory — site enhancements (after theme main.js)
 * 1) Mobile nav: chevron toggles one-level submenu; label links navigate
 * 2) Fluid desktop wheel scrolling with touch and reduced-motion safeguards
 */
/* Shared WhatsApp contact link, mounted outside page animation wrappers. */
(function () {
  "use strict";

  function mountWhatsApp() {
    if (document.getElementById("nikki-whatsapp")) return;

    var message = "Hi Nikki Advisory, I'm interested in your business setup and advisory services. Could you please guide me on the next steps?";
    var link = document.createElement("a");
    link.id = "nikki-whatsapp";
    link.className = "nikki-whatsapp";
    link.href = "https://wa.me/971521559885?text=" + encodeURIComponent(message);
    link.target = "_blank";
    link.rel = "noopener noreferrer";
    link.setAttribute("aria-label", "Chat with Nikki Advisory on WhatsApp at +971 52 155 9885 (opens in a new tab)");

    // Reuse the existing brand glyph as a vector, centered by its visible bounds.
    var svgNamespace = "http://www.w3.org/2000/svg";
    var icon = document.createElementNS(svgNamespace, "svg");
    icon.setAttribute("class", "nikki-whatsapp__icon");
    icon.setAttribute("viewBox", "0 0 771 771");
    icon.setAttribute("width", "32");
    icon.setAttribute("height", "32");
    icon.setAttribute("fill", "currentColor");
    icon.setAttribute("aria-hidden", "true");
    icon.setAttribute("focusable", "false");
    var iconPath = document.createElementNS(svgNamespace, "path");
    iconPath.setAttribute("d", "M657.5 112.0Q603.5 58.0 533.5 29.0Q463.5 0.0 387.5 0.0Q283.5 0.0 194.5 52.0Q107.5 103.0 57.5 189.0Q4.5 279.0 4.5 382.0Q4.5 485.0 55.5 573.0L1.5 771.0L204.5 718.0Q289.5 765.0 386.5 765.0H387.5Q490.5 765.0 579.5 713.0Q666.5 662.0 717.5 575.0Q769.5 486.0 769.5 383.0Q769.5 306.0 740.5 236.0Q711.5 166.0 657.5 112.0ZM387.5 700.0Q299.5 700.0 225.5 656.0L213.5 649.0L93.5 681.0L125.5 563.0L117.5 551.0Q69.5 474.0 69.5 382.0Q69.5 296.0 112.5 222.0Q154.5 150.0 226.5 108.0Q301.5 65.0 387.5 65.0Q450.5 65.0 508.5 89.0Q566.5 113.0 611.5 158.0Q656.5 203.0 680.5 261.0Q704.5 319.0 704.5 382.0Q704.5 469.0 661.5 543.0Q619.5 615.0 547.5 657.0Q473.5 700.0 387.5 700.0ZM561.5 462.0Q507.5 435.0 496.5 431.0Q488.5 428.0 483.5 428.5Q478.5 429.0 474.5 436.0Q466.5 449.0 444.5 473.0Q440.5 478.0 435.5 478.5Q430.5 479.0 423.5 476.0L417.5 473.0Q377.5 456.0 347.0 428.5Q316.5 401.0 293.5 362.0Q290.5 356.0 292.0 352.0Q293.5 348.0 297.5 343.0Q300.5 340.0 308.5 331.0L312.5 326.0Q316.5 321.0 320.5 313.0L321.5 310.0Q325.5 303.0 321.5 293.0L291.5 222.0Q287.5 212.0 281.5 208.0Q278.5 206.0 272.5 206.0H251.5Q237.5 206.0 226.5 218.0L224.5 220.0Q211.5 233.0 204.5 246.0Q192.5 269.0 192.5 298.0Q192.5 327.0 210.5 362.0Q219.5 380.0 231.5 396.0L233.5 399.0Q257.5 433.0 285.5 461.0Q338.5 516.0 395.5 540.0Q420.5 551.0 448.5 560.0Q476.5 569.0 509.5 564.0Q525.5 562.0 545.5 549.0Q568.5 534.0 574.0 519.0Q579.5 504.0 580.5 490.5Q581.5 477.0 579.5 473.5Q577.5 470.0 566.5 465.0Z");
    icon.appendChild(iconPath);

    var label = document.createElement("span");
    label.className = "nikki-whatsapp__label";
    label.textContent = "Chat on WhatsApp";
    label.setAttribute("aria-hidden", "true");

    link.appendChild(icon);
    link.appendChild(label);
    document.body.appendChild(link);
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", mountWhatsApp, { once: true });
  } else {
    mountWhatsApp();
  }
})();

/* Phone, email and WhatsApp links are enquiry routes too: count each click as contact_click. */
(function () {
  "use strict";

  function contactMethod(href) {
    if (/^tel:/i.test(href)) return "phone";
    if (/^mailto:/i.test(href)) return "email";
    if (/^(https?:\/\/(wa\.me|api\.whatsapp\.com)\/|whatsapp:)/i.test(href)) return "whatsapp";
    return "";
  }

  function linkArea(link) {
    if (link.id === "nikki-whatsapp") return "floating_button";
    if (link.closest(".header-bar-wrap")) return "top_bar";
    if (link.closest("header, .nikki-menu, nav")) return "header";
    if (link.closest("footer")) return "footer";
    if (link.closest("form, .nv-success, [role='dialog']")) return "enquiry_form";
    return "page_content";
  }

  // Capture phase: some page handlers stop propagation on their own links.
  document.addEventListener("click", function (event) {
    var link = event.target instanceof Element && event.target.closest("a[href]");
    var method = link && contactMethod(link.getAttribute("href") || "");
    if (method && window.NikkiConsent && window.NikkiConsent.track) {
      window.NikkiConsent.track("contact_click", { contact_method: method, link_area: linkArea(link) });
    }
  }, true);
})();

(function ($) {
  // Guard against invalid usage of jQuery .load to prevent TypeError when url is not a string
  if ($ && $.fn && typeof $.fn.load === "function") {
    var _originalLoad = $.fn.load;
    $.fn.load = function (url, params, callback) {
      if (typeof url !== "string") {
        // If url is not a string, skip the call to avoid errors
        return this;
      }
      return _originalLoad.apply(this, arguments);
    };
  }

  "use strict";

  /* ---------- Mobile nav ---------- */
  function unbindThemeDropdownHandlers() {
    $(document).off("click", ".responsive-menu .dropdown-item");
    $(document).off("click", ".responsive-menu .dropdown-item.dropdown-active");
    $(document).off("click", ".responsive-menu .dropdown-item-inner");
  }

  function toggleItem($item) {
    if (!$item || !$item.length) return;
    var opening = !$item.hasClass("dropdown-active");

    $(".responsive-menu > nav > ul > li.dropdown-item")
      .not($item)
      .removeClass("dropdown-active")
      .children("button.services-menu-trigger")
      .attr("aria-expanded", "false");

    if (opening) {
      $item.addClass("dropdown-active");
    } else {
      $item.removeClass("dropdown-active");
    }
    $item.children("button.services-menu-trigger").attr("aria-expanded", String(opening));
  }

  $(function () {
    unbindThemeDropdownHandlers();

    $(document).on(
      "click",
      ".responsive-menu .menu-toggle-icon, .responsive-menu li.dropdown-item > i.las",
      function (e) {
        e.preventDefault();
        e.stopPropagation();
        var $item = $(this).closest("li.dropdown-item");
        toggleItem($item);
      }
    );

    $(document).on("click", ".responsive-menu li.dropdown-item > a", function (e) {
      e.stopPropagation();
    });

    $(document).on("click", ".responsive-menu li.dropdown-item > button.services-menu-trigger", function (e) {
      e.preventDefault();
      e.stopPropagation();
      toggleItem($(this).closest("li.dropdown-item"));
    });

    var $desktopServices = $(".menu-wrap nav > ul > li.dropdown-item").filter(function () {
      return $(this).children("button.services-menu-trigger").length > 0;
    });
    $desktopServices.on("mouseenter focusin", function () {
      $(this).children("button.services-menu-trigger").attr("aria-expanded", "true");
    });
    $desktopServices.on("mouseleave focusout", function () {
      var item = this;
      setTimeout(function () {
        if (!item.matches(":hover") && !item.matches(":focus-within")) {
          $(item).children("button.services-menu-trigger").attr("aria-expanded", "false");
        }
      }, 0);
    });
  });
})(jQuery);

/* ---------- Fluid desktop wheel scrolling ---------- */
(function () {
  "use strict";

  function prefersReducedMotion() {
    return (
      window.matchMedia &&
      window.matchMedia("(prefers-reduced-motion: reduce)").matches
    );
  }

  function hasFinePointer() {
    return (
      !window.matchMedia ||
      window.matchMedia("(hover: hover) and (pointer: fine)").matches
    );
  }

  function initFluidScroll() {
    if (prefersReducedMotion() || !hasFinePointer()) return;

    var currentY = window.scrollY || window.pageYOffset || 0;
    var targetY = currentY;
    var frameId = 0;

    function pageLimit() {
      return Math.max(
        0,
        document.documentElement.scrollHeight - window.innerHeight
      );
    }

    function clamp(value, min, max) {
      return Math.min(max, Math.max(min, value));
    }

    function nestedScrollerCanMove(node, delta) {
      var element = node && node.nodeType === 1 ? node : node.parentElement;

      while (element && element !== document.body) {
        var style = window.getComputedStyle(element);
        var scrollable = /(auto|scroll)/.test(style.overflowY);

        if (scrollable && element.scrollHeight > element.clientHeight + 1) {
          if (delta < 0 && element.scrollTop > 0) return true;
          if (
            delta > 0 &&
            element.scrollTop + element.clientHeight < element.scrollHeight - 1
          ) {
            return true;
          }
        }

        element = element.parentElement;
      }

      return false;
    }

    function finishAt(position) {
      if (frameId) window.cancelAnimationFrame(frameId);
      frameId = 0;
      currentY = position;
      targetY = position;
      document.documentElement.classList.remove("is-smooth-wheel");
    }

    function animate() {
      if (document.documentElement.classList.contains("nv-modal-open")) {
        finishAt(window.scrollY || 0);
        return;
      }
      var distance = targetY - currentY;
      currentY += distance * 0.14;

      if (Math.abs(distance) < 0.5) {
        currentY = targetY;
        window.scrollTo(0, currentY);
        finishAt(currentY);
        return;
      }

      window.scrollTo(0, currentY);
      frameId = window.requestAnimationFrame(animate);
    }

    function onWheel(event) {
      if (
        document.documentElement.classList.contains("nv-modal-open") ||
        event.defaultPrevented ||
        event.ctrlKey ||
        event.metaKey ||
        event.shiftKey ||
        prefersReducedMotion() ||
        !hasFinePointer()
      ) {
        return;
      }

      if (
        event.target.closest &&
        event.target.closest("input, textarea, select, [contenteditable='true']")
      ) {
        return;
      }

      var delta = event.deltaY;
      if (!delta || Math.abs(delta) <= Math.abs(event.deltaX)) return;

      if (event.deltaMode === 1) delta *= 32;
      if (event.deltaMode === 2) delta *= window.innerHeight;
      if (nestedScrollerCanMove(event.target, delta)) return;

      delta = clamp(delta, -220, 220);

      if (!frameId) {
        currentY = window.scrollY || window.pageYOffset || 0;
        targetY = currentY;
      }

      var nextTarget = clamp(targetY + delta, 0, pageLimit());
      if (nextTarget === targetY) return;

      event.preventDefault();
      targetY = nextTarget;
      document.documentElement.classList.add("is-smooth-wheel");

      if (!frameId) frameId = window.requestAnimationFrame(animate);
    }

    function syncToViewport() {
      if (!frameId) {
        currentY = window.scrollY || window.pageYOffset || 0;
        targetY = currentY;
      }
    }

    function stopForDirectInput() {
      if (frameId) {
        finishAt(window.scrollY || window.pageYOffset || 0);
      }
    }

    window.addEventListener("wheel", onWheel, { passive: false });
    window.addEventListener("scroll", syncToViewport, { passive: true });
    window.addEventListener("resize", syncToViewport, { passive: true });
    window.addEventListener("keydown", stopForDirectInput);
    window.addEventListener("pointerdown", stopForDirectInput, { passive: true });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", initFluidScroll);
  } else {
    initFluidScroll();
  }
})();
