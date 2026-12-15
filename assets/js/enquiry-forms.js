(function () {
  'use strict';

  var siteKey = '6LcmK_otAAAAAJ1QL6jqv696ZSiECMfCrgG78paT';
  var endpoint = '/assets/mail/send-enquiry.php';

  // ---- Lead attribution (runs on every page, before the no-form early return) ----
  // Visitors often land on an article from LinkedIn or Google and enquire pages
  // later. Each page view is a "touch"; one is kept per tab in sessionStorage
  // and reported with the enquiry. Paths only: query strings can carry click IDs.
  var attributionKey = 'nikki_attribution';

  function currentTouch() {
    var params = new URLSearchParams(location.search);
    var referrerHost = '';
    try { referrerHost = document.referrer ? new URL(document.referrer).host : ''; } catch (_) { /* Opaque referrer. */ }
    var kind = params.get('utm_source') ? 'campaign' :
      referrerHost === location.host ? 'internal' : referrerHost ? 'referral' : 'direct';
    return {
      kind: kind, // 'campaign' | 'referral' | 'direct' | 'internal'
      source: params.get('utm_source') || (kind === 'referral' ? referrerHost : kind),
      medium: params.get('utm_medium') || (kind === 'referral' ? 'referral' : ''),
      campaign: params.get('utm_campaign') || '',
      landing: location.pathname
    };
  }

  function storedTouch() {
    try { return JSON.parse(sessionStorage.getItem(attributionKey)); } catch (_) { return null; }
  }

  /**
   * Decide which touch this session's enquiry is credited to.
   * @param {object|null} stored  touch kept so far; null on the session's first page view
   * @param {object} current      this page view, from currentTouch()
   * @returns {object} the touch to keep (and report in the staff email)
   */
  function chooseAttribution(stored, current) {
    // Last non-direct touch, as GA4 credits sessions: a tagged campaign or an
    // external referral replaces the kept touch; direct visits and internal
    // clicks never overwrite a real source.
    var known = stored && typeof stored === 'object' && typeof stored.kind === 'string';
    if (current.kind === 'campaign' || current.kind === 'referral') return current;
    if (known) return stored;
    // First view of this tab. An internal referrer here means a new tab or
    // blocked storage: the real source is unknown, not "internal".
    return current.kind === 'internal' ? Object.assign({}, current, { source: 'unknown' }) : current;
  }

  var sessionTouch = chooseAttribution(storedTouch(), currentTouch());
  try { sessionStorage.setItem(attributionKey, JSON.stringify(sessionTouch)); } catch (_) { /* Private mode: fall back per page. */ }
  // ---------------------------------------------------------------------------

  var forms = document.querySelectorAll('form[data-enquiry-form]');
  if (!forms.length) return;

  var captcha;
  function loadCaptcha() {
    if (captcha) return captcha;
    captcha = new Promise(function (resolve, reject) {
      var script = document.createElement('script');
      var timeout = window.setTimeout(failed, 10000);
      function failed() {
        window.clearTimeout(timeout);
        script.remove();
        reject(new Error('reCAPTCHA did not load'));
      }
      script.src = 'https://www.google.com/recaptcha/api.js?render=' + encodeURIComponent(siteKey);
      script.async = true;
      script.onload = function () {
        if (!window.grecaptcha) return failed();
        window.grecaptcha.ready(function () {
          window.clearTimeout(timeout);
          resolve(window.grecaptcha);
        });
      };
      script.onerror = failed;
      document.head.appendChild(script);
    });
    // Permit a retry after a network failure and handle prewarming rejections.
    captcha.catch(function () { captcha = null; });
    return captcha;
  }

  function withTimeout(promise, milliseconds, message) {
    return new Promise(function (resolve, reject) {
      var timeout = window.setTimeout(function () { reject(new Error(message)); }, milliseconds);
      Promise.resolve(promise).then(function (value) {
        window.clearTimeout(timeout);
        resolve(value);
      }, function (error) {
        window.clearTimeout(timeout);
        reject(error);
      });
    });
  }

  function flag(iso) {
    return String.fromCodePoint(127397 + iso.charCodeAt(0), 127397 + iso.charCodeAt(1));
  }

  var countryPickerCount = 0;
  var openCountryPicker = null;

  function addPhoneCodes(form) {
    var phone = form.querySelector('input[name="phone"]');
    if (!phone || !window.NIKKI_COUNTRY_CODES) return;
    var wrap = document.createElement('div');
    wrap.className = 'nikki-phone';
    var select = document.createElement('select');
    select.name = 'dial_code';
    select.className = 'nikki-dial-code';
    select.setAttribute('aria-label', 'Phone country calling code');
    select.autocomplete = 'tel-country-code';
    // Keep the native select as the form value, including countries that share a code.
    select.hidden = true;
    select.tabIndex = -1;
    var control = document.createElement('div');
    control.className = 'nikki-dial-control';
    var trigger = document.createElement('button');
    trigger.type = 'button';
    trigger.className = 'nikki-dial-trigger';
    trigger.setAttribute('aria-haspopup', 'dialog');
    trigger.setAttribute('aria-expanded', 'false');
    var label = document.createElement('span');
    label.className = 'nikki-dial-label';
    label.setAttribute('aria-hidden', 'true');
    window.NIKKI_COUNTRY_CODES.forEach(function (country) {
      var option = document.createElement('option');
      option.value = country[2];
      option.textContent = flag(country[0]) + ' ' + country[1] + ' (' + country[2] + ')';
      option.dataset.flag = flag(country[0]);
      option.defaultSelected = country[0] === 'AE';
      option.selected = country[0] === 'AE';
      select.appendChild(option);
    });
    function updateCode() {
      var option = select.options[select.selectedIndex];
      if (!option) return;
      label.textContent = option.dataset.flag + ' ' + option.value;
      control.title = option.textContent;
      trigger.setAttribute('aria-label', 'Country calling code: ' + option.textContent);
    }
    select.addEventListener('change', updateCode);
    phone.parentNode.insertBefore(wrap, phone);
    trigger.appendChild(label);
    control.appendChild(trigger);
    control.appendChild(select);
    wrap.appendChild(control);
    wrap.appendChild(phone);
    updateCode();
    phone.autocomplete = 'tel-national';
    phone.inputMode = 'tel';
    if (!phone.placeholder || /^\+\d/.test(phone.placeholder)) phone.placeholder = 'Your phone number';

    var id = 'nikki-country-' + (++countryPickerCount);
    var popup = document.createElement('div');
    popup.id = id;
    popup.className = 'nikki-country-picker';
    popup.hidden = true;
    popup.setAttribute('role', 'dialog');
    popup.setAttribute('aria-label', 'Choose a country calling code');
    trigger.setAttribute('aria-controls', id);
    var searchLabel = document.createElement('label');
    searchLabel.className = 'nikki-country-search-label';
    searchLabel.htmlFor = id + '-search';
    searchLabel.textContent = 'Search country or calling code';
    var search = document.createElement('input');
    search.id = searchLabel.htmlFor;
    search.className = 'nikki-country-search';
    search.type = 'search';
    search.placeholder = 'Country or code, e.g. India or +91';
    search.autocomplete = 'off';
    search.spellcheck = false;
    search.setAttribute('role', 'combobox');
    search.setAttribute('aria-autocomplete', 'list');
    search.setAttribute('aria-expanded', 'false');
    search.setAttribute('aria-controls', id + '-list');
    var list = document.createElement('ul');
    list.id = id + '-list';
    list.className = 'nikki-country-list';
    list.setAttribute('role', 'listbox');
    list.setAttribute('aria-label', 'Countries and calling codes');
    var summary = document.createElement('p');
    summary.className = 'nikki-country-summary';
    summary.setAttribute('role', 'status');
    popup.appendChild(searchLabel);
    popup.appendChild(search);
    popup.appendChild(list);
    popup.appendChild(summary);
    // Stay outside scrolling cards, but inside a containing dialog so its focus
    // trap and inert background do not block the country search.
    (form.closest('[role="dialog"]') || document.body).appendChild(popup);
    var matches = [];
    var active = -1;

    function normalize(value) {
      return value.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase().trim();
    }

    function positionPopup() {
      if (popup.hidden) return;
      var rect = trigger.getBoundingClientRect();
      var viewport = window.visualViewport;
      var viewportTop = viewport ? viewport.offsetTop : 0;
      var viewportHeight = viewport ? viewport.height : window.innerHeight;
      var viewportWidth = document.documentElement.clientWidth;
      var width = Math.min(360, viewportWidth - 24);
      var below = viewportTop + viewportHeight - rect.bottom - 12;
      var above = rect.top - viewportTop - 12;
      var upwards = below < 220 && above > below;
      popup.style.width = width + 'px';
      popup.style.maxHeight = Math.max(0, Math.min(viewportHeight - 24, Math.max(140, Math.min(360, upwards ? above : below)))) + 'px';
      popup.style.left = Math.max(12, Math.min(rect.left, viewportWidth - width - 12)) + 'px';
      var top = upwards ? rect.top - popup.offsetHeight - 6 : rect.bottom + 6;
      popup.style.top = Math.max(viewportTop + 12, Math.min(top, viewportTop + viewportHeight - popup.offsetHeight - 12)) + 'px';
    }

    function setActive(index) {
      active = index;
      Array.prototype.forEach.call(list.children, function (option, i) {
        option.classList.toggle('is-active', i === active);
      });
      var option = list.children[active];
      if (option) {
        search.setAttribute('aria-activedescendant', option.id);
        option.scrollIntoView({ block: 'nearest' });
      } else {
        search.removeAttribute('aria-activedescendant');
      }
    }

    function renderCountries() {
      var query = normalize(search.value);
      var numeric = /^\+?[\d\s()-]+$/.test(query);
      var digits = query.replace(/\D/g, '');
      matches = window.NIKKI_COUNTRY_CODES.map(function (country, index) {
        return { country: country, index: index };
      }).filter(function (item) {
        return !query || (numeric && digits ? item.country[2].slice(1).indexOf(digits) === 0 :
          normalize(item.country[1]).indexOf(query) !== -1 || item.country[0].toLowerCase() === query);
      }).sort(function (first, second) {
        function exact(item) {
          return normalize(item.country[1]) === query || item.country[0].toLowerCase() === query ||
            (numeric && digits && item.country[2] === '+' + digits) ? 1 : 0;
        }
        return exact(second) - exact(first);
      });
      var fragment = document.createDocumentFragment();
      matches.forEach(function (item, index) {
        var option = document.createElement('li');
        option.id = id + '-option-' + index;
        option.className = 'nikki-country-option';
        option.dataset.index = index;
        option.setAttribute('role', 'option');
        option.setAttribute('aria-selected', String(item.index === select.selectedIndex));
        var countryName = document.createElement('span');
        countryName.textContent = flag(item.country[0]) + ' ' + item.country[1];
        var code = document.createElement('span');
        code.className = 'nikki-country-code';
        code.textContent = item.country[2];
        option.appendChild(countryName);
        option.appendChild(code);
        fragment.appendChild(option);
      });
      list.replaceChildren(fragment);
      summary.textContent = matches.length ? matches.length + (matches.length === 1 ? ' country found' : ' countries found') : 'No countries found. Try a country name or calling code.';
      var selected = query ? 0 : matches.findIndex(function (item) { return item.index === select.selectedIndex; });
      setActive(matches.length ? Math.max(0, selected) : -1);
      positionPopup();
    }

    function closePopup(restoreFocus) {
      popup.hidden = true;
      trigger.setAttribute('aria-expanded', 'false');
      search.setAttribute('aria-expanded', 'false');
      if (openCountryPicker === closePopup) openCountryPicker = null;
      if (restoreFocus) trigger.focus();
    }

    function openPopup(query) {
      if (openCountryPicker && openCountryPicker !== closePopup) openCountryPicker(false);
      openCountryPicker = closePopup;
      search.value = query || '';
      popup.hidden = false;
      trigger.setAttribute('aria-expanded', 'true');
      search.setAttribute('aria-expanded', 'true');
      positionPopup();
      renderCountries();
      search.focus({ preventScroll: true });
    }

    function chooseCountry(index) {
      if (!matches[index]) return;
      select.selectedIndex = matches[index].index;
      select.dispatchEvent(new Event('change', { bubbles: true }));
      closePopup(true);
    }

    trigger.addEventListener('click', function () {
      if (popup.hidden) openPopup();
      else closePopup(true);
    });
    trigger.addEventListener('keydown', function (event) {
      if (event.key === 'ArrowDown' || event.key === 'ArrowUp') {
        event.preventDefault();
        openPopup();
      } else if (event.key.length === 1 && event.key !== ' ' && !event.ctrlKey && !event.metaKey && !event.altKey) {
        event.preventDefault();
        openPopup(event.key);
      }
    });
    search.addEventListener('input', renderCountries);
    search.addEventListener('keydown', function (event) {
      if (event.key === 'ArrowDown' || event.key === 'ArrowUp') {
        event.preventDefault();
        if (matches.length) setActive((active + (event.key === 'ArrowDown' ? 1 : -1) + matches.length) % matches.length);
      } else if (event.key === 'Home' && matches.length) {
        event.preventDefault();
        setActive(0);
      } else if (event.key === 'End' && matches.length) {
        event.preventDefault();
        setActive(matches.length - 1);
      } else if (event.key === 'Enter') {
        event.preventDefault();
        chooseCountry(active);
      } else if (event.key === 'Escape') {
        event.preventDefault();
        event.stopPropagation();
        closePopup(true);
      } else if (event.key === 'Tab') {
        event.preventDefault();
        closePopup(false);
        (event.shiftKey ? trigger : phone).focus();
      }
    });
    list.addEventListener('click', function (event) {
      var option = event.target.closest('[role="option"]');
      if (option) chooseCountry(Number(option.dataset.index));
    });
    document.addEventListener('pointerdown', function (event) {
      if (!popup.hidden && !control.contains(event.target) && !popup.contains(event.target)) closePopup(false);
    });
    document.addEventListener('focusin', function (event) {
      if (!popup.hidden && !control.contains(event.target) && !popup.contains(event.target)) closePopup(false);
    });
    window.addEventListener('resize', positionPopup);
    window.addEventListener('scroll', positionPopup, { passive: true, capture: true });
    if (window.visualViewport) {
      window.visualViewport.addEventListener('resize', positionPopup);
      window.visualViewport.addEventListener('scroll', positionPopup);
    }
    form.addEventListener('reset', function () {
      closePopup(false);
      requestAnimationFrame(updateCode);
    });
  }

  function statusFor(form) {
    var status = form.querySelector('[data-pc-status], [data-sv-status], [data-sa-status], [data-bh-status], #result, .enquiry-status');
    if (status) return status;
    status = document.createElement('p');
    status.className = 'enquiry-status';
    status.setAttribute('role', 'status');
    status.setAttribute('aria-live', 'polite');
    var button = form.querySelector('[type="submit"]');
    (button.closest('.form-submit') || button).insertAdjacentElement('afterend', status);
    return status;
  }

  function setStatus(status, state, message) {
    status.dataset.state = state;
    status.textContent = message;
  }

  function showFieldError(field, message, suggestion) {
    var error = document.getElementById(field.id + '-error');
    // Preserve an existing suggestion across blur: replacing a pressed button
    // between pointerdown and click would swallow the visitor's correction.
    if (error && (error.dataset.message !== message || error.dataset.suggestion !== (suggestion || ''))) {
      error.dataset.message = message;
      error.dataset.suggestion = suggestion || '';
      error.textContent = message;
      if (suggestion) {
        error.textContent = 'Did you mean ';
        var correction = document.createElement('button');
        correction.type = 'button';
        correction.className = 'enquiry-email-suggestion';
        correction.textContent = suggestion;
        correction.setAttribute('aria-label', 'Use email address ' + suggestion);
        correction.addEventListener('click', function () {
          // Only an explicit visitor action applies a suggested correction.
          field.value = suggestion;
          field.dispatchEvent(new Event('input', { bubbles: true }));
          field.focus();
        });
        error.appendChild(correction);
        error.appendChild(document.createTextNode('?'));
      }
      error.hidden = !message;
    }
    if (message) field.setAttribute('aria-invalid', 'true');
    else field.removeAttribute('aria-invalid');
    return !message;
  }

  function validateInline(form, field) {
    if (form.dataset.submitted === 'true') return showFieldError(field, '');
    var message = '';
    var value = field.value.trim();
    var suggestion = '';
    if (field.required && (field.type === 'checkbox' ? !field.checked : !value)) message = ({ name: 'Please enter your full name.', email: 'Please enter your email address.',
      phone: 'Please enter your phone or WhatsApp number.', service_required: 'Please select a service.' })[field.name] || 'Please complete this field.';
    else if (field.name === 'email' && value) {
      var email = window.NikkiEmail && window.NikkiEmail.validate(field.value);
      if (!email || !email.valid) {
        suggestion = email && email.suggestion;
        message = suggestion ? 'Did you mean ' + suggestion + '?' : 'Enter a valid email, such as you@company.com.';
      }
    } else if (field.name === 'phone' && value) {
      var dialCode = form.elements.dial_code ? form.elements.dial_code.value : '';
      var number = value.replace(/[\s().-]+/g, '');
      if (dialCode && number.indexOf(dialCode) === 0) number = number.slice(dialCode.length);
      if (!/^\+[1-9]\d{0,5}$/.test(dialCode) || !/^\d{6,15}$/.test(number) || (dialCode + number).replace(/\D/g, '').length > 15) message = 'Choose your country code and enter a valid phone number (6–15 digits in total).';
    }
    if (!message && field.maxLength > -1 && field.value.length > field.maxLength) message = 'Please shorten this response to ' + field.maxLength + ' characters.';
    if (!message && field.validity.patternMismatch) message = field.title || 'Please check this field.';
    return showFieldError(field, message, suggestion);
  }

  forms.forEach(function (form, formIndex) {
    addPhoneCodes(form);
    var formName = form.dataset.leadForm || form.dataset.enquiryForm || 'general-enquiry';
    form.addEventListener('input', function () {
      if (window.NikkiConsent && window.NikkiConsent.track) {
        window.NikkiConsent.track('form_start', { form_name: formName, landing_page: location.pathname });
      }
    }, { once: true });
    // Start the security library while the visitor types, without executing a
    // token or loading it merely because the consultation dialog opens.
    form.addEventListener('input', function () { loadCaptcha().catch(function () {}); }, { once: true });
    // Use one accessible validation experience for every form, including Enter
    // submissions. Native type=email alone cannot detect provider misspellings.
    form.noValidate = true;
    var fields = Array.prototype.slice.call(form.querySelectorAll('input:not([type="hidden"]), select:not([name="dial_code"]), textarea')).filter(function (field) {
      return field.name && field.name !== 'company_site' && field.name !== 'website';
    });
    fields.forEach(function (field, fieldIndex) {
      if (!field.id) field.id = 'enquiry-' + formIndex + '-' + fieldIndex;
      var errorId = field.id + '-error';
      if (!document.getElementById(errorId)) {
        var error = document.createElement('p');
        error.id = errorId;
        error.className = 'enquiry-field-error';
        error.hidden = true;
        var container = field.closest('.nikki-phone') || (field.type === 'checkbox' && field.closest('label')) || field;
        container.insertAdjacentElement('afterend', error);
      }
      var describedBy = (field.getAttribute('aria-describedby') || '').split(/\s+/).filter(Boolean);
      if (describedBy.indexOf(errorId) === -1) describedBy.push(errorId);
      field.setAttribute('aria-describedby', describedBy.join(' '));
      document.getElementById(errorId).setAttribute('aria-live', 'polite');
      if (field.name === 'email') {
        field.maxLength = 254;
        field.autocomplete = 'email';
        field.inputMode = 'email';
        field.setAttribute('autocapitalize', 'none');
        field.spellcheck = false;
      } else if (field.name === 'name') field.maxLength = 120;
      else if (field.name === 'phone') field.maxLength = 32;
      else if (field.tagName === 'TEXTAREA') field.maxLength = 4000;
      else if (field.type === 'text' && field.maxLength < 0) field.maxLength = 500;
      field.addEventListener('blur', function () { validateInline(form, field); });
      field.addEventListener('input', function () { if (field.hasAttribute('aria-invalid')) validateInline(form, field); });
      field.addEventListener('change', function () { if (field.hasAttribute('aria-invalid')) validateInline(form, field); });
    });
    if (form.elements.dial_code) form.elements.dial_code.addEventListener('change', function () {
      if (form.elements.phone.value) validateInline(form, form.elements.phone);
    });
    var status = statusFor(form);
    status.setAttribute('role', 'status');
    status.setAttribute('aria-live', 'polite');
    status.setAttribute('aria-atomic', 'true');
    var button = form.querySelector('[type="submit"]');

    // Capture before older page handlers that previously opened mailto drafts.
    form.addEventListener('submit', async function (event) {
      event.preventDefault();
      event.stopImmediatePropagation();
      if (button.disabled || form.dataset.submitted === 'true') return;
      var invalid = fields.filter(function (field) { return !validateInline(form, field); });
      if (invalid.length) {
        setStatus(status, 'error', 'Please check the highlighted fields.');
        invalid[0].focus();
        return;
      }
      if ((form.elements.company_site && form.elements.company_site.value) ||
          (form.elements.website && form.elements.website.value)) return;

      // Snapshot the validated values before CAPTCHA; later typing must never
      // replace them with unvalidated values while verification is pending.
      var data = new FormData(form);
      data.set('email', window.NikkiEmail.validate(form.elements.email.value).email);
      data.set('form_id', formName);
      // Session attribution, not just this page: a LinkedIn visitor may read an
      // article first and enquire later. Never let attribution block a lead.
      var touch = sessionTouch || currentTouch();
      data.set('lead_source', touch.source || 'unknown');
      data.set('utm_medium', touch.medium || '');
      data.set('utm_campaign', touch.campaign || '');
      data.set('landing_page', location.origin + (touch.landing || location.pathname));
      data.set('form_page', location.origin + location.pathname);
      button.disabled = true;
      button.setAttribute('aria-busy', 'true');
      var label = button.querySelector('[data-submit-label]');
      var originalLabel = label && label.textContent;
      if (label) label.textContent = 'Sending your enquiry…';
      setStatus(status, '', 'Preparing your enquiry…');
      var requestTimer;
      try {
        var grecaptcha = await loadCaptcha();
        // Always mint a fresh token at submission; typing only loads the library.
        var token = await withTimeout(grecaptcha.execute(siteKey, { action: 'enquiry' }), 10000,
          'Verification is taking too long. Please try again.');
        data.set('g-recaptcha-response', token);
        var controller = new AbortController();
        requestTimer = window.setTimeout(function () { controller.abort(); }, 45000);
        setStatus(status, '', 'Sending your enquiry…');
        var response = await fetch(endpoint, { method: 'POST', body: data, credentials: 'same-origin', signal: controller.signal, headers: { 'Accept': 'application/json' } });
        var result = await response.json();
        if (!response.ok || result.success !== true) {
          if (result.errors) Object.keys(result.errors).forEach(function (name) {
            var field = form.elements.namedItem(name);
            if (field) showFieldError(field, result.errors[name], name === 'email' ? result.suggestion : '');
          });
          var firstError = form.querySelector('[aria-invalid="true"]');
          if (firstError) firstError.focus();
          throw new Error(result.message || 'The enquiry could not be sent.');
        }
        setStatus(status, 'success', result.message);
        form.reset();
        fields.forEach(function (field) { showFieldError(field, ''); });
        form.dataset.submitted = 'true';
        if (!result.duplicate && window.NikkiConsent && window.NikkiConsent.track) {
          window.NikkiConsent.track('generate_lead', { form_name: formName, landing_page: location.pathname });
        }
        form.dispatchEvent(new CustomEvent('nikki:enquiry-success', { bubbles: true, detail: { form: form } }));
      } catch (error) {
        setStatus(status, 'error', error.name === 'AbortError' ?
          'Delivery has not been confirmed because the connection timed out. Please check your email or contact info@nikkiadvisory.com before submitting again.' :
          error.message && !/reCAPTCHA|fetch|JSON|Unexpected/i.test(error.message) ? error.message : 'We could not send your enquiry. Please try again or email info@nikkiadvisory.com.');
      } finally {
        window.clearTimeout(requestTimer);
        button.disabled = form.dataset.submitted === 'true';
        button.removeAttribute('aria-busy');
        if (label) label.textContent = originalLabel;
      }
    }, true);
  });
})();
