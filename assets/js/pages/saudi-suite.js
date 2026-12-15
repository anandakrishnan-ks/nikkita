/** Saudi Arabia enquiry: CTA tracking; form start and submission are handled by enquiry-forms.js. */
(function () {
  "use strict";
  var root = document.querySelector(".saudi-suite");
  if (!root) return;

  function track(eventName, details) {
    if (!window.NikkiConsent || !window.NikkiConsent.allows('analytics')) return;
    var payload = Object.assign({ event: eventName, page_type: "saudi_business_setup", landing_page: location.pathname }, details || {});
    var params = Object.assign({}, payload);
    delete params.event;
    window.NikkiConsent.track(eventName, params);
    document.dispatchEvent(new CustomEvent("nikki:tracking", { detail: payload }));
  }

  root.querySelectorAll("[data-sa-cta]").forEach(function (link) {
    link.addEventListener("click", function () {
      track("cta_click", { cta_name: link.dataset.saCta, cta_destination: link.getAttribute("href") });
    });
  });

  // Form start, lead attribution and generate_lead live in enquiry-forms.js for every form.
})();
