/** Shared mainland-page FAQ, lead-form, and conversion tracking behavior. */
(function () {
  "use strict";

  function track(eventName, details) {
    if (!window.NikkiConsent || !window.NikkiConsent.allows('analytics')) return;
    var pageRoot = document.querySelector(".mainland-redesign");
    var payload = Object.assign(
      {
        event: eventName,
        page_type:
          (pageRoot && pageRoot.getAttribute("data-page-type")) ||
          "mainland_service",
        landing_page: window.location.pathname,
      },
      details || {},
    );

    var params = Object.assign({}, payload);
    delete params.event;
    window.NikkiConsent.track(eventName, params);
    document.dispatchEvent(
      new CustomEvent("nikki:tracking", { detail: payload }),
    );
  }

  document
    .querySelectorAll(".mainland-redesign .faq-q")
    .forEach(function (button) {
      button.addEventListener("click", function () {
        var item = button.closest(".faq-item");
        if (!item) return;

        var opening = !item.classList.contains("open");
        item.classList.toggle("open", opening);
        button.setAttribute("aria-expanded", String(opening));

        var indicator = button.lastElementChild;
        if (indicator && indicator.classList.contains("faq-indicator")) {
          indicator.classList.toggle("la-plus", !opening);
          indicator.classList.toggle("la-minus", opening);
        } else if (indicator) {
          indicator.textContent = opening ? "−" : "+";
        }
      });
    });

  document
    .querySelectorAll(".mainland-redesign [data-track-cta]")
    .forEach(function (link) {
      link.addEventListener("click", function () {
        track("cta_click", {
          cta_name: link.getAttribute("data-track-cta"),
          cta_destination: link.getAttribute("href"),
        });
      });
    });

  // Form start, lead attribution and generate_lead live in enquiry-forms.js for every form,
  // so each is counted once and only after the server accepts the enquiry.
})();
