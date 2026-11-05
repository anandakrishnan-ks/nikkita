/* Shared desktop disclosures. Mobile navigation keeps its existing controls. */
(function () {
  "use strict";

  var desktop = window.matchMedia("(min-width: 1025px)");
  var disclosures = [];
  var header = document.querySelector(".header-wrap");
  var banner = header && (header.closest("main") || document).querySelector(".hero-slider-wrap, .visual-breadcrumb, .breadcrumb-area");

  function initDisclosure(nav) {
    var trigger = nav.querySelector(".nikki-setup-trigger");
    var menu = nav.querySelector(".nikki-setup-menu");
    var tabs = Array.prototype.slice.call(menu.querySelectorAll('[role="tab"]'));
    var panels = Array.prototype.slice.call(menu.querySelectorAll('[role="tabpanel"]'));
    var closeTimer;
    var openSource;

    function cancelClose() {
      window.clearTimeout(closeTimer);
    }

    function isOpen() {
      return trigger.getAttribute("aria-expanded") === "true";
    }

    function setOpen(open, source) {
      cancelClose();
      open = open && desktop.matches;
      if (open) {
        disclosures.forEach(function (disclosure) {
          if (disclosure.nav !== nav) disclosure.close();
        });
        var anchor = menu.offsetParent.getBoundingClientRect();
        var gutter = parseFloat(getComputedStyle(nav).getPropertyValue("--page-pad-x")) || 20;
        var container = header.querySelector(".custom-container").getBoundingClientRect();
        var right = Math.min(window.innerWidth - gutter, container.right - gutter);
        var left = Math.max(gutter, right - menu.offsetWidth);
        menu.style.left = (left - anchor.left) + "px";
        menu.style.right = "auto";
        var bottom = header.getBoundingClientRect().bottom;
        menu.style.top = (bottom + 8 - anchor.top) + "px";
        // Keep the floating panel compact, with the banner visible around it.
        // Short screens scroll the menu content rather than extending the panel.
        var available = Math.max(1, window.innerHeight - bottom - 24);
        var bannerLimit = banner ? Math.max(280, banner.getBoundingClientRect().height * 0.55) : 344;
        var preferred = window.innerWidth < 1400 ? 288 : 344;
        var height = Math.floor(Math.min(preferred, bannerLimit, available));
        menu.style.setProperty("--nikki-menu-height", height + "px");
      }
      nav.classList.toggle("is-open", open);
      trigger.setAttribute("aria-expanded", String(open));
      menu.inert = !open;
      openSource = open ? source : null;
    }

    function selectTab(index, focus) {
      tabs.forEach(function (tab, current) {
        var selected = current === index;
        tab.setAttribute("aria-selected", String(selected));
        tab.tabIndex = selected ? 0 : -1;
        panels[current].hidden = !selected;
      });
      panels[index].scrollTop = 0;
      if (focus) tabs[index].focus();
    }

    nav.addEventListener("pointerenter", function (event) {
      if (event.pointerType !== "mouse" || !desktop.matches) return;
      cancelClose();
      if (!isOpen()) setOpen(true, "hover");
    });

    nav.addEventListener("pointerleave", function (event) {
      if (event.pointerType !== "mouse") return;
      closeTimer = window.setTimeout(function () {
        if (!nav.contains(document.activeElement)) setOpen(false);
      }, 180);
    });

    trigger.addEventListener("click", function () {
      // A click after hovering pins the disclosure open, including on touch laptops.
      if (isOpen() && openSource === "hover") setOpen(true, "click");
      else setOpen(!isOpen(), "click");
    });

    trigger.addEventListener("keydown", function (event) {
      if (event.key !== "ArrowDown" || !desktop.matches) return;
      event.preventDefault();
      setOpen(true, "keyboard");
      var first = menu.querySelector('[role="tab"][aria-selected="true"], .nikki-services-grid a') || menu.querySelector("a[href], button");
      if (first) first.focus();
    });

    nav.addEventListener("focusin", cancelClose);
    nav.addEventListener("focusout", function (event) {
      if (!nav.contains(event.relatedTarget)) setOpen(false);
    });

    // Keep the page's smooth-wheel handler out of the scrollable jurisdiction list.
    menu.addEventListener("wheel", function (event) {
      var scroller = event.target.closest(".nikki-setup-panel, .nikki-services-grid, .nikki-setup-main, .nikki-setup-layout");
      while (scroller && scroller !== menu) {
        if (scroller.scrollHeight > scroller.clientHeight + 1) {
          event.stopPropagation();
          break;
        }
        scroller = scroller.parentElement;
      }
    }, { passive: true });

    tabs.forEach(function (tab, index) {
      tab.addEventListener("click", function () {
        selectTab(index, false);
      });
      tab.addEventListener("keydown", function (event) {
        var next;
        if (event.key === "ArrowRight") next = (index + 1) % tabs.length;
        else if (event.key === "ArrowLeft") next = (index + tabs.length - 1) % tabs.length;
        else if (event.key === "Home") next = 0;
        else if (event.key === "End") next = tabs.length - 1;
        else return;
        event.preventDefault();
        selectTab(next, true);
      });
    });

    document.addEventListener("keydown", function (event) {
      if (event.key !== "Escape" || !isOpen()) return;
      event.preventDefault();
      setOpen(false);
      trigger.focus();
    });

    document.addEventListener("click", function (event) {
      if (!nav.contains(event.target)) setOpen(false);
    });

    Array.prototype.forEach.call(nav.parentElement.children, function (sibling) {
      if (sibling === nav) return;
      sibling.addEventListener("pointerenter", function (event) {
        if (event.pointerType === "mouse") setOpen(false);
      });
    });

    window.addEventListener("resize", function () { setOpen(false); });
    window.addEventListener("scroll", function () { setOpen(false); }, { passive: true });

    disclosures.push({ nav: nav, close: function () { setOpen(false); } });
  }

  Array.prototype.forEach.call(document.querySelectorAll(".menu-wrap .nikki-setup-nav"), initDisclosure);
})();
