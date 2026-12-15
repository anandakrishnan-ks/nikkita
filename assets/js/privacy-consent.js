/** Basic consent: no measurement requests until the relevant permission exists. */
(function () {
  'use strict';
  var key = 'nikki_cookie_consent';
  var lifetime = 180 * 24 * 60 * 60 * 1000;
  var measurementId = 'G-4BPSQ0WML5';
  var containerId = 'GTM-MDLWDKW8';
  var analyticsLoaded = false;
  var containerLoaded = false;

  function valid(raw) {
    try {
      var value = JSON.parse(raw);
      return value && value.version === 1 && typeof value.analytics === 'boolean' &&
        typeof value.marketing === 'boolean' && Number.isFinite(value.savedAt) &&
        value.savedAt <= Date.now() && Date.now() - value.savedAt < lifetime ? value : null;
    } catch (_) { return null; }
  }
  function read() {
    var cookie = document.cookie.split('; ').find(function (entry) { return entry.indexOf(key + '=') === 0; });
    // The cookie is authoritative if localStorage was cleared or is unavailable.
    if (cookie) {
      try { return valid(decodeURIComponent(cookie.slice(key.length + 1))); } catch (_) { return null; }
    }
    try { return valid(localStorage.getItem(key)); } catch (_) { return null; }
  }
  var preference = read();
  function get() {
    return { necessary: true, analytics: !!(preference && preference.analytics),
      marketing: !!(preference && preference.marketing), decided: !!preference };
  }
  function allows(category) { return get()[category] === true; }

  window.dataLayer = window.dataLayer || [];
  window.gtag = window.gtag || function () { window.dataLayer.push(arguments); };
  function googleConsent() {
    return { analytics_storage: allows('analytics') ? 'granted' : 'denied',
      ad_storage: allows('marketing') ? 'granted' : 'denied',
      ad_user_data: allows('marketing') ? 'granted' : 'denied',
      ad_personalization: allows('marketing') ? 'granted' : 'denied',
      functionality_storage: 'granted', security_storage: 'granted', personalization_storage: 'denied' };
  }
  window.gtag('consent', 'default', googleConsent());
  window.gtag('set', 'ads_data_redaction', true);
  window.gtag('set', 'url_passthrough', false);

  function load(src) {
    var script = document.createElement('script');
    script.async = true;
    script.src = src;
    document.head.appendChild(script);
  }
  function activate() {
    window['ga-disable-' + measurementId] = !allows('analytics');
    if (allows('analytics') && !analyticsLoaded) {
      analyticsLoaded = true;
      window.gtag('js', new Date());
      window.gtag('config', measurementId, { allow_google_signals: allows('marketing'),
        allow_ad_personalization_signals: allows('marketing') });
      load('https://www.googletagmanager.com/gtag/js?id=' + measurementId);
    }
    // This retained container can contain arbitrary vendor tags. Require BOTH
    // optional categories rather than assuming every published tag checks consent.
    if (allows('analytics') && allows('marketing') && !containerLoaded) {
      containerLoaded = true;
      window.dataLayer.push({ 'gtm.start': Date.now(), event: 'gtm.js' });
      load('https://www.googletagmanager.com/gtm.js?id=' + containerId);
    }
  }
  function clearOptionalCookies() {
    var domains = ['', location.hostname, '.' + location.hostname];
    var parts = location.hostname.split('.');
    while (parts.length > 1) {
      domains.push('.' + parts.join('.'));
      parts.shift();
    }
    document.cookie.split(';').forEach(function (entry) {
      var name = entry.trim().split('=')[0];
      if (!/^(?:_ga(?:_|$)|_gid$|_gat|_gcl_|_fbp$|_fbc$)/.test(name)) return;
      domains.forEach(function (domain) {
        document.cookie = name + '=; Max-Age=0; Path=/; SameSite=Lax' + (domain ? '; Domain=' + domain : '');
      });
    });
  }
  function changed(previous) {
    var current = get();
    window.gtag('consent', 'update', googleConsent());
    var revoked = (previous.analytics && !current.analytics) || (previous.marketing && !current.marketing);
    if (revoked) {
      window['ga-disable-' + measurementId] = true;
      clearOptionalCookies();
    }
    document.dispatchEvent(new CustomEvent('nikki:consent-change', { detail: current }));
    // Reload removes already executed third-party code and its event listeners.
    if (revoked && (analyticsLoaded || containerLoaded)) location.reload();
    else activate();
  }
  function save(choices) {
    var previous = get();
    preference = { version: 1, necessary: true, analytics: choices.analytics === true,
      marketing: choices.marketing === true, savedAt: Date.now() };
    var serialized = JSON.stringify(preference);
    try { localStorage.setItem(key, serialized); } catch (_) { /* Cookie fallback. */ }
    document.cookie = key + '=' + encodeURIComponent(serialized) + '; Path=/; Max-Age=' +
      lifetime / 1000 + '; SameSite=Lax' + (location.protocol === 'https:' ? '; Secure' : '');
    changed(previous);
  }
  /**
   * Record one measurement event, only with analytics consent.
   * gtag('event') reaches GA4 directly; gtag.js ignores plain dataLayer objects
   * (verified 14 Dec 2026), so the object push is kept only for GTM-managed tags.
   */
  function track(name, params) {
    if (!allows('analytics')) return;
    var data = params || {};
    window.gtag('event', name, data);
    var push = { event: name };
    Object.keys(data).forEach(function (field) { push[field] = data[field]; });
    window.dataLayer.push(push);
  }
  window.NikkiConsent = { get: get, allows: allows, save: save, track: track,
    open: function () { document.dispatchEvent(new Event('nikki:open-preferences')); } };
  window.addEventListener('storage', function (event) {
    if (event.key !== key && event.key !== null) return;
    var previous = get();
    preference = event.key === null ? null : valid(event.newValue);
    changed(previous);
  });
  activate();
})();
