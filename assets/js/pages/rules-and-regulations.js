(function () {
  "use strict";

  const hub = document.querySelector("[data-regulatory-hub]");
  if (!hub) return;

  const filterGroup = hub.querySelector("[data-regulatory-filters]");
  const filters = [...filterGroup.querySelectorAll("[data-regulatory-filter]")];
  const allCountries = filterGroup.querySelector("[data-regulatory-filter='all']");
  const groups = hub.querySelectorAll("[data-regulatory-country]");
  const count = hub.querySelector("[data-regulatory-count]");

  const motion = window.matchMedia("(prefers-reduced-motion: no-preference)");
  const revealed = new WeakSet();
  const revealObserver = typeof window.IntersectionObserver === "function" && typeof Element.prototype.animate === "function"
    ? new IntersectionObserver((records, observer) => {
      for (const record of records) {
        const article = record.target;
        if (!record.isIntersecting || article.closest("[hidden]") || revealed.has(article)) continue;
        observer.unobserve(article);
        revealed.add(article);
        if (motion.matches && !article.matches(":focus-within")) {
          article.animate(
            [{ transform: "translateY(16px)" }, { transform: "translateY(0)" }],
            { duration: 500, easing: "cubic-bezier(0.2, 0.7, 0.2, 1)" }
          );
        }
      }
    }, { rootMargin: "0px 0px -24px 0px" })
    : null;

  function filterUpdates(selectedFilter) {
    revealObserver?.disconnect();
    const country = selectedFilter.dataset.regulatoryFilter;
    let visibleCount = 0;

    filters.forEach((filter) => {
      filter.setAttribute("aria-pressed", String(filter === selectedFilter));
    });

    for (const group of groups) {
      group.hidden = country !== "all" && group.dataset.regulatoryCountry !== country;
      if (group.hidden) continue;
      for (const update of group.querySelectorAll("[data-regulatory-update]")) {
        visibleCount++;
        if (revealObserver && !revealed.has(update)) revealObserver.observe(update);
      }
    }

    count.textContent = `${visibleCount} ${visibleCount === 1 ? "update" : "updates"}`;
  }

  filters.forEach((filter, index) => {
    filter.addEventListener("click", () => filterUpdates(filter));
    filter.addEventListener("keydown", (event) => {
      let next;
      if (event.key === "ArrowRight") next = (index + 1) % filters.length;
      else if (event.key === "ArrowLeft") next = (index + filters.length - 1) % filters.length;
      else if (event.key === "Home") next = 0;
      else if (event.key === "End") next = filters.length - 1;
      else return;

      event.preventDefault();
      filterUpdates(filters[next]);
      filters[next].focus();
    });
  });

  window.addEventListener("hashchange", () => {
    const target = document.getElementById(window.location.hash.slice(1));
    if (!target?.closest("[data-regulatory-country]")?.hidden) return;
    filterUpdates(allCountries);
    target.scrollIntoView();
  });

  filterUpdates(allCountries);
  filterGroup.hidden = false;
})();
