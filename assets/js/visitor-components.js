/** Shared cookie UI and a once-per-session consultation invitation. */
(function () {
  'use strict';
  if (!window.NikkiConsent || document.getElementById('nikki-visitors')) return;
  var consent = window.NikkiConsent;
  var root = document.createElement('div');
  root.id = 'nikki-visitors';
  root.className = 'nikki-visitors';
  root.innerHTML = `
    <section class="nv-cookie" aria-labelledby="nv-cookie-title" hidden>
      <span class="nv-eyebrow">Your privacy, your choice</span>
      <h2 id="nv-cookie-title">A considered experience.</h2>
      <p>We use necessary cookies to keep this website working. With your permission, analytics help us improve your experience, and marketing cookies help us understand our advertising. You choose what to allow. <a href="/privacy-policy#cookies-links">Privacy Policy</a></p>
      <div class="nv-cookie-actions"><button class="nv-button" type="button" data-consent="all">Accept All</button><button class="nv-button nv-button--secondary" type="button" data-consent="none">Reject Non-Essential</button></div>
      <button class="nv-text-button" type="button" data-preferences>Manage Cookie Preferences</button>
    </section>
    <div class="nv-dialog" id="nv-preferences-dialog" role="dialog" aria-modal="true" aria-labelledby="nv-preferences-title" aria-describedby="nv-preferences-description" hidden>
      <section class="nv-panel nv-preferences">
        <button class="nv-close" type="button" data-close aria-label="Close cookie preferences">×</button>
        <span class="nv-eyebrow">Privacy at Nikki Advisory</span>
        <h2 id="nv-preferences-title" tabindex="-1">Your cookie preferences</h2>
        <p id="nv-preferences-description">Choose the cookies you are comfortable with. Optional cookies stay off until you allow them. You can change your choice anytime in the footer.</p>
        <div class="nv-categories">
          <div class="nv-category"><div><label for="nv-necessary">Necessary <span class="nv-optional">· Always active</span></label><p id="nv-necessary-help">Remember your privacy choice, prevent repeated popups, and securely process enquiries. Enquiry forms load Google reCAPTCHA for spam protection when you start typing.</p></div><div class="nv-switch"><input id="nv-necessary" type="checkbox" checked disabled aria-describedby="nv-necessary-help"></div></div>
          <div class="nv-category"><div><label for="nv-analytics">Analytics</label><p id="nv-analytics-help">Help us understand page visits and improve the website using Google Analytics.</p></div><div class="nv-switch"><input id="nv-analytics" type="checkbox" aria-describedby="nv-analytics-help"></div></div>
          <div class="nv-category"><div><label for="nv-marketing">Marketing &amp; advertising</label><p id="nv-marketing-help">Allow advertising measurement and relevant marketing. Our shared tag container runs only when both analytics and marketing are allowed.</p></div><div class="nv-switch"><input id="nv-marketing" type="checkbox" aria-describedby="nv-marketing-help"></div></div>
        </div>
        <div class="nv-preference-actions"><button class="nv-button" type="button" data-consent="custom">Save Preferences</button><button class="nv-button nv-button--secondary" type="button" data-consent="none">Reject Non-Essential</button></div>
        <button class="nv-text-button" type="button" data-consent="all">Accept All</button>
      </section>
    </div>
    <div class="nv-dialog" id="nv-lead-dialog" role="dialog" aria-modal="true" aria-labelledby="nv-lead-title" hidden>
      <section class="nv-panel nv-lead">
        <div class="nv-window-actions">
          <button class="nv-close nv-minimize" type="button" data-minimize aria-label="Minimize consultation form" title="Minimize to floating button"><svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true"><path d="M5 16h14"/></svg></button>
          <button class="nv-close" type="button" data-close aria-label="Close consultation form" title="Close consultation form">×</button>
        </div>
        <div class="nv-lead-grid">
          <div class="nv-lead-story">
            <img class="nv-lead-photo" data-src="/assets/images/shared/photography/business-planning-640.webp" alt="Waterfront business district in the UAE" width="640" height="427" decoding="async">
            <div class="nv-lead-story-content"><span class="nv-eyebrow">Clarity for your next chapter</span><h2 id="nv-lead-title" tabindex="-1">Your ambition.<br><em>A clear way forward.</em></h2><p>From your first business decision to your next market, move forward with considered, practical advice.</p><ul class="nv-benefits"><li>Business setup across the UAE &amp; GCC</li><li>Guidance shaped around your business</li><li>One partner, from formation to growth</li></ul></div>
          </div>
          <div class="nv-lead-content">
            <img class="nv-lead-logo" data-src="/assets/images/brand/logo-300.webp" width="300" height="104" alt="Nikki Advisory" decoding="async">
            <div data-lead-intro><h3>Let’s talk about your business.</h3><p class="nv-lead-intro">Tell us a little about your plans. We’ll help with the next step.</p></div>
            <form class="nv-form" data-enquiry-form="consultation-popup" data-inline-validation novalidate action="/assets/mail/send-enquiry.php" method="post">
              <div class="nv-fields">
                <div class="nv-field"><label for="nv-name">Full Name <span aria-hidden="true">*</span></label><input id="nv-name" name="name" autocomplete="name" placeholder="Your full name" maxlength="120" required aria-describedby="nv-name-error"><p id="nv-name-error" class="nv-field-error" hidden></p></div>
                <div class="nv-field"><label for="nv-email">Work Email <span aria-hidden="true">*</span></label><input id="nv-email" type="email" name="email" autocomplete="email" placeholder="you@company.com" maxlength="254" required aria-describedby="nv-email-error"><p id="nv-email-error" class="nv-field-error" hidden></p></div>
                <div class="nv-field nv-field--full"><label for="nv-phone">Phone / WhatsApp <span aria-hidden="true">*</span></label><input id="nv-phone" type="tel" name="phone" autocomplete="tel-national" placeholder="50 123 4567" maxlength="32" required aria-describedby="nv-phone-error"><p id="nv-phone-error" class="nv-field-error" hidden></p></div>
                <div class="nv-field nv-field--mobile-full"><label for="nv-company">Company Name <span class="nv-optional">(optional)</span></label><input id="nv-company" name="company_name" autocomplete="organization" placeholder="Your company" maxlength="200"></div>
                <div class="nv-field nv-field--mobile-full"><label for="nv-service">Service Required <span aria-hidden="true">*</span></label><select id="nv-service" name="service_required" required aria-describedby="nv-service-error"><option value="">Select a service</option><option>Business Setup — UAE</option><option>Business Setup — Saudi Arabia</option><option>Business Setup — Bahrain</option><option>PRO &amp; Government Services</option><option>Corporate Compliance</option><option>Accounting &amp; Bookkeeping</option><option>Business Structuring</option><option>Business Support</option><option>Company Liquidation</option><option>Other / I need guidance</option></select><p id="nv-service-error" class="nv-field-error" hidden></p></div>
                <div class="nv-field nv-field--full"><label for="nv-message">Message / Requirements <span class="nv-optional">(optional)</span></label><textarea id="nv-message" name="message" rows="2" maxlength="4000" placeholder="What would you like help with?"></textarea></div>
              </div>
              <div class="nv-honeypot" aria-hidden="true"><label for="nv-company-site">Leave this field empty</label><input id="nv-company-site" name="company_site" tabindex="-1" autocomplete="off"></div>
              <input type="hidden" name="lead_source"><input type="hidden" name="landing_page">
              <button class="nv-button nv-submit" type="submit"><span data-submit-label>Get a Free Consultation</span><span aria-hidden="true" data-submit-arrow>↗</span></button>
              <p class="enquiry-status" role="status" aria-live="polite" aria-atomic="true" tabindex="-1"></p>
              <p class="nv-form-note">* Required fields. By submitting, you agree that we may contact you about this enquiry. See our <a href="/privacy-policy">Privacy Policy</a>. No marketing subscription.</p>
              <p class="nv-form-note">Protected by reCAPTCHA. Google’s <a href="https://policies.google.com/privacy" target="_blank" rel="noopener noreferrer">Privacy Policy</a> and <a href="https://policies.google.com/terms" target="_blank" rel="noopener noreferrer">Terms</a> apply when you submit.</p>
            </form>
            <div class="nv-success" hidden role="status" aria-live="polite" tabindex="-1"><span class="nv-success-mark" aria-hidden="true">✓</span><span class="nv-eyebrow">Your next chapter starts here</span><h3>Thank you for reaching out.</h3><p>Your enquiry is with our advisory team. We’ll review your plans and get back to you shortly.</p><p>Prefer to speak now? <a href="https://wa.me/971521559885" target="_blank" rel="noopener noreferrer">Chat with us on WhatsApp</a>.</p><button class="nv-button" type="button" data-close>Continue Exploring</button></div>
          </div>
        </div>
      </section>
    </div>
    <button class="nv-launcher" type="button" data-open-lead aria-label="Open free consultation form" aria-haspopup="dialog" aria-controls="nv-lead-dialog" aria-expanded="false">
      <svg width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M14 3H6a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V9z"/><path d="M14 3v6h6M8 13h8M8 17h5"/></svg>
      <span class="nv-launcher-label" aria-hidden="true">Free consultation</span>
    </button>`;
  document.body.appendChild(root);
  var banner = root.querySelector('.nv-cookie');
  var preferences = document.getElementById('nv-preferences-dialog');
  var lead = document.getElementById('nv-lead-dialog');
  var launcher = root.querySelector('[data-open-lead]');
  var desktop = window.matchMedia('(min-width: 1025px)');
  var active = null;
  var previousFocus;
  var inertElements = [];
  var scrollPosition = 0;
  var bodyStyle;
  var shown = false;
  var closeTimer;
  var finishClose;
  var sessionKey = 'nikki_lead_shown';
  var cooldownKey = 'nikki_lead_last_shown';
  var submittedKey = 'nikki_lead_submitted';
  var cooldown = 7 * 24 * 60 * 60 * 1000;
  var compact = window.matchMedia('(max-width: 1024px), (pointer: coarse)').matches;
  var popupDelay = 5000;
  var eligibleAt = Date.now() + popupDelay;
  var scrolled = false;
  var timer;
  var frame;

  function read(store, key) { try { return window[store].getItem(key); } catch (_) { return null; } }
  function write(store, key, value) { try { window[store].setItem(key, value); } catch (_) { /* In-memory session state remains. */ } }
  function hasSubmitted() { return read('localStorage', submittedKey) === 'true'; }
  function suppressLead() {
    var last = Number(read('localStorage', cooldownKey));
    return shown || hasSubmitted() || read('sessionStorage', sessionKey) === 'true' ||
      (last > 0 && Date.now() - last < cooldown);
  }
  function updateBanner() {
    banner.hidden = consent.get().decided || !!active;
    launcher.hidden = !!active;
    launcher.setAttribute('aria-expanded', String(active === lead));
  }
  function lock() {
    scrollPosition = window.scrollY;
    bodyStyle = document.body.getAttribute('style');
    document.documentElement.classList.add('nv-modal-open');
    document.body.style.position = 'fixed';
    document.body.style.top = -scrollPosition + 'px';
    document.body.style.width = '100%';
    inertElements = Array.prototype.filter.call(document.body.children, function (node) { return node !== root && !node.inert; });
    inertElements.forEach(function (node) { node.inert = true; });
  }
  function unlock() {
    inertElements.forEach(function (node) { node.inert = false; });
    inertElements = [];
    if (bodyStyle === null) document.body.removeAttribute('style');
    else document.body.setAttribute('style', bodyStyle);
    document.documentElement.classList.remove('nv-modal-open');
    var behavior = document.documentElement.style.scrollBehavior;
    document.documentElement.style.scrollBehavior = 'auto';
    window.scrollTo(0, scrollPosition);
    document.documentElement.style.scrollBehavior = behavior;
    if (previousFocus && previousFocus.isConnected && previousFocus !== document.body && previousFocus.getClientRects().length) previousFocus.focus({ preventScroll: true });
  }
  function close(immediate, minimizing) {
    if (!active) return;
    if (active.classList.contains('is-closing')) {
      if (immediate && finishClose) finishClose();
      return;
    }
    var dialog = active;
    dialog.classList.toggle('is-minimizing', !!minimizing);
    dialog.classList.add('is-closing');
    function finish() {
      window.clearTimeout(closeTimer);
      dialog.hidden = true;
      dialog.classList.remove('is-closing', 'is-minimizing');
      active = null;
      updateBanner();
      unlock();
      if (dialog === lead && desktop.matches) launcher.focus({ preventScroll: true });
      finishClose = null;
    }
    finishClose = finish;
    if (immediate || window.matchMedia('(prefers-reduced-motion: reduce)').matches) finish();
    else closeTimer = window.setTimeout(finish, 180);
  }
  function open(dialog) {
    if (active) close(true);
    previousFocus = document.activeElement;
    active = dialog;
    dialog.hidden = false;
    lock();
    updateBanner();
    dialog.querySelector('.nv-panel').scrollTop = 0;
    dialog.querySelector('[tabindex="-1"]').focus({ preventScroll: true });
  }
  function openPreferences() {
    var value = consent.get();
    document.getElementById('nv-analytics').checked = value.analytics;
    document.getElementById('nv-marketing').checked = value.marketing;
    open(preferences);
  }
  function openLead() {
    if (active === lead && !lead.classList.contains('is-closing')) return;
    shown = true;
    write('sessionStorage', sessionKey, 'true');
    write('localStorage', cooldownKey, String(Date.now()));
    lead.querySelectorAll('img[data-src]').forEach(function (image) { image.src = image.dataset.src; });
    // Closing and minimizing only hide the existing form, preserving its values.
    // Manual access remains available during the automatic invitation cooldown.
    open(lead);
  }
  document.addEventListener('nikki:open-preferences', openPreferences);
  document.addEventListener('click', function (event) {
    if (event.target.closest('[data-cookie-preferences]')) openPreferences();
  });
  root.addEventListener('click', function (event) {
    if (event.target.closest('[data-open-lead]')) openLead();
    if (event.target.closest('[data-minimize]')) close(false, true);
    if (event.target.closest('[data-preferences]')) openPreferences();
    if (event.target.closest('[data-close]') || event.target === active) close();
    var choice = event.target.closest('[data-consent]');
    if (!choice) return;
    var mode = choice.dataset.consent;
    if (active === preferences) close(true);
    consent.save({ analytics: mode === 'all' || (mode === 'custom' && document.getElementById('nv-analytics').checked),
      marketing: mode === 'all' || (mode === 'custom' && document.getElementById('nv-marketing').checked) });
  });
  document.addEventListener('keydown', function (event) {
    if (!active) return;
    if (event.key === 'Escape') { event.preventDefault(); close(); }
    if (event.key !== 'Tab') return;
    var items = Array.prototype.filter.call(active.querySelectorAll('a[href],button,input,select,textarea,[tabindex="0"]'), function (item) {
      return !item.disabled && item.tabIndex >= 0 && item.getClientRects().length;
    });
    var first = items[0], last = items[items.length - 1];
    if (event.shiftKey && (document.activeElement === first || !items.includes(document.activeElement))) {
      event.preventDefault(); last.focus();
    } else if (!event.shiftKey && (document.activeElement === last || !items.includes(document.activeElement))) {
      event.preventDefault(); first.focus();
    }
  });
  document.addEventListener('focusin', function (event) {
    if (active && !active.contains(event.target)) active.querySelector('[data-close]').focus({ preventScroll: true });
  });
  document.addEventListener('nikki:consent-change', function () {
    updateBanner();
    eligibleAt = Math.max(eligibleAt, Date.now() + popupDelay);
    checkScroll();
  });
  document.addEventListener('nikki:enquiry-success', function (event) {
    write('localStorage', submittedKey, 'true');
    if (event.detail.form !== root.querySelector('.nv-form')) return;
    root.querySelector('.nv-form').hidden = true;
    root.querySelector('[data-lead-intro]').hidden = true;
    var success = root.querySelector('.nv-success');
    success.hidden = false;
    success.focus({ preventScroll: true });
  });

  function checkScroll() {
    if (suppressLead()) return;
    window.clearTimeout(timer);
    var remaining = eligibleAt - Date.now();
    if (remaining > 0) { timer = window.setTimeout(checkScroll, remaining + 50); return; }
    if (!scrolled || document.visibilityState !== 'visible' || active || !banner.hidden) return;
    if (document.activeElement && document.activeElement.closest('form, #fixed-sidebar, .nikki-setup-menu, .nikki-services-menu')) return;
    if (document.querySelector('#fixed-sidebar.active, .nikki-setup-nav.is-open')) return;
    var distance = document.documentElement.scrollHeight - window.innerHeight;
    if (distance < window.innerHeight * .5 || window.scrollY / distance < (compact ? .6 : .5)) return;
    openLead();
  }
  // Privacy/legal and error pages remain available without an automatic enquiry.
  var excluded = /\/(?:contact-us|privacy-policy|terms-and-conditions|refund-cancellation-policy|404)(?:\.html)?\/?$/.test(location.pathname) ||
    document.querySelector('meta[name="robots"][content*="noindex"]');
  if (!excluded && !suppressLead()) {
    window.addEventListener('scroll', function () {
      if (active) return;
      scrolled = window.scrollY > 0;
      if (!frame) frame = window.requestAnimationFrame(function () { frame = null; checkScroll(); });
    }, { passive: true });
    window.addEventListener('resize', checkScroll, { passive: true });
    document.addEventListener('visibilitychange', checkScroll);
    document.addEventListener('focusout', function () { window.setTimeout(checkScroll, 0); });
    checkScroll();
  }
  updateBanner();
})();
