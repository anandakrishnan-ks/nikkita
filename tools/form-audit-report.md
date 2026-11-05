# Nikki Advisory form audit — 4 November 2026

Local implementation audit: 40 embedded page forms plus one shared consultation
popup across all 59 HTML pages. Every form uses `assets/js/enquiry-forms.js` and
`assets/mail/send-enquiry.php`; there are no separate enquiry endpoints.

## Findings and corrections

| Area | Finding | Result |
| --- | --- | --- |
| Email | HTML email checks and PHP's format filter accepted provider typos. | Matching browser/PHP validation rejects malformed addresses and 64 explicit gmail/outlook/hotmail/yahoo/icloud typos. |
| Suggestions | No correction flow. | “Did you mean visitor@gmail.com?” appears beside the field; only a visitor click applies it. Typed addresses are never silently corrected. |
| Business email | No need for a provider allowlist. | Custom domains, subdomains, plus tags and punycode domains remain accepted; no fuzzy comparisons against unfamiliar business names. |
| Normalization | Email handling differed between forms. | Outer whitespace is trimmed; only the domain is lowercased; local-part spelling/case is preserved. Controls, including header injection, are rejected. |
| Required fields | The backend checked core contact fields and the popup service, missing other page requirements. | Reviewed per-form rules enforce every required field, explicit consent and allowed/readonly selections. Unknown form IDs are rejected. |
| Phone | Non-popup checks were weaker; backend omitted combined international length. | Shared validation checks punctuation, country-code syntax and 6–15 digits with the dial code counted toward the 15-digit maximum. |
| Feedback | Inline field feedback existed only in the popup. | All forms have linked inline messages, invalid-field focus and announced submission status. Enter and button submissions share the handler. |
| Duplicates | Browser button disabling was the only request-level guard. | All forms lock while sending and after success. Server file locks and ten-minute accepted-content receipts prevent concurrent/retried notification pairs. Duplicate receipts do not generate another analytics lead event. |
| Delivery | Staff SMTP acceptance already determined success; acknowledgement is optional. | Retained that behavior and the existing SMTP/reCAPTCHA configuration. Invalid fields are rejected before CAPTCHA/SMTP. SMTP errors retain form values and permit retry. Timeouts remain unconfirmed. |
| Lead storage | No database/CRM lead persistence exists in this source. | Staff email remains the enquiry record. New temporary receipts contain hashes/timestamps only; no contact details are written to them. |
| Shared styles | Pages without a static form omitted shared form CSS, despite having the runtime popup. | The form stylesheet now loads once on every page; the CSS builder preserves it separately from generated page bundles. |
| Mobile | Several page styles left inputs below 16px. | Shared 16px mobile inputs avoid automatic iOS input zoom; suggestion controls retain 44px touch height. |
| Popup | Green overlays, text, controls and success states. | Footer beige `#f8ecdd`, emerald `#032d25` headings/buttons, dark body text `#37342f`, gold accents and existing Montserrat/Marcellus fonts; warm neutral styles also cover its country picker and floating launcher. |

No SMTP credentials, private configuration, environment variables, mail provider,
recipient configuration, existing tracking consent gates or email templates were
changed. Existing workspace work was retained.

## Form inventory

All forms below require name, phone and email. The final column lists additional
required fields; optional fields and select choices are recorded in
`assets/mail/form-rules.json` and checked against the actual markup by
`tools/audit-forms.py`.

| Source | Submission form ID | Additional required fields |
| --- | --- | --- |
| `abu-dhabi-mainland.html` | `abu-dhabi-mainland` | — |
| `accounting-bookkeeping.html` | `accounting-bookkeeping` | service_required, country, consent |
| `adgm.html` | `adgm-company-formation` | proposed_activity |
| `ajman-free-zone-company-formation.html` | `ajman-free-zone-company-formation` | — |
| `ajman-nuventures-company-formation.html` | `ajman-nuventures-company-formation` | proposed_activity |
| `ajman-offshore.html` | `ajman-offshore-company-formation` | proposed_activity |
| `bahrain-pricing.html` | `bahrain` | jurisdiction, business_activity, consent |
| `bahrain.html` | `bahrain-business-setup` | business_activity, consent |
| `business-setup-uae.html` | `uae-business-setup` | proposed_activity, consent |
| `business-structuring.html` | `business-structuring` | service_required, country, consent |
| `business-support.html` | `business-support` | service_required, country, consent |
| `company-liquidation.html` | `company-liquidation` | service_required, country, consent |
| `contact-us.html` | `contact-us` | interest |
| `corporate-compliance.html` | `corporate-compliance` | service_required, country, consent |
| `dafza.html` | `dafza-company-formation` | — |
| `difc-company-formation.html` | `difc-company-formation` | — |
| `dmcc.html` | `dmcc-company-formation` | — |
| `dubai-mainland.html` | `dubai-mainland` | proposed_activity, consent |
| `dubai-silicon-oasis.html` | `dso-company-formation` | — |
| `dubai-south.html` | `dubai-south-company-formation` | proposed_activity |
| `ifza.html` | `ifza-company-formation` | proposed_activity |
| `index.html` | `home` | interest |
| `jafza-company-formation.html` | `jafza-company-formation` | proposed_activity |
| `jafza-offshore.html` | `jafza-offshore-company-formation` | proposed_activity |
| `kezad-company-formation.html` | `kezad-company-formation` | proposed_activity |
| `masdar.html` | `masdar-city-company-formation` | proposed_activity |
| `meydan-free-zone-company-formation.html` | `meydan-free-zone-company-formation` | proposed_activity |
| `pricing.html` | `pricing-overview` | jurisdiction, business_activity, consent |
| `pro-government-services.html` | `pro-services` | service_required, country, consent |
| `rak-icc.html` | `rak-icc-company-formation` | proposed_activity |
| `rakez.html` | `rakez-company-formation` | proposed_activity, consent |
| `saudi-arabia-pricing.html` | `saudi-arabia` | jurisdiction, business_activity, consent |
| `saudi-arabia.html` | `saudi-business-setup` | business_activity, consent |
| `services.html` | `all-services` | service_required, country, consent |
| `shams.html` | `shams-company-formation` | — |
| `sharjah-mainland.html` | `sharjah-mainland` | — |
| `spc-free-zone-company-formation.html` | `spc-company-formation` | — |
| `uae-free-zone-pricing.html` | `uae-free-zone` | jurisdiction, business_activity, consent |
| `uae-mainland-pricing.html` | `uae-mainland` | jurisdiction, business_activity, consent |
| `uae-offshore-pricing.html` | `uae-offshore` | jurisdiction, business_activity, consent |
| `assets/js/visitor-components.js` | `consultation-popup` | service_required |

The shared popup is created by `assets/js/visitor-components.js` on every page,
including homepage, contact, service, pricing, blog, legal and error pages.
Automatic invitation exclusions and manual reopening behavior are preserved.

## Verification

- Form inventory and exact HTML/server required/choice-rule parity for 41 form definitions; shared assets checked on all 59 HTML pages.
- 101 matching browser/PHP email cases: 11 accepted addresses, 26 unsupported/malformed inputs and 64 suggested provider corrections.
- Real bundled PHPMailer against a temporary local TLS SMTP capture: accepted staff/customer messages for every form; missing required fields for every form; typo, malformed, array and header-injection rejection; consent/choice/phone rejection; concurrency, replay, failure/retry, SMTP timeout, recipient isolation and FPM/LiteSpeed response hooks.
- Browser runs for every embedded form at 1440px and 390px, plus popup runs at 1440px, 768px, 390px and 320px (568px-high small-screen viewport): inline errors, explicit suggestion clicks, failed delivery, retained entries, retries, duplicate clicks, success/reset and responsive fit.
- Existing visitor-component regression: all 59 integrations, country search, consent, keyboard/focus behavior, minimize/reopen, scroll thresholds, CAPTCHA and network deadlines.
- Local dependency crawl: no missing runtime dependencies or broken internal navigation. The broader unused-file check still reports pre-existing development files such as `.git/` and `tools/performance/node_modules/`; it is not a clean overall audit.
- Local SEO/schema audit passes. PHP syntax and JavaScript syntax checks pass.

Browser report/screenshots: `/tmp/nikki-form-audit/`. Visitor report/screenshots:
`/tmp/nikki-visitor-audit/`. No test email leaves the local SMTP capture; browser
mail/CAPTCHA/tracking requests are mocked.

## Operational limits and maintenance

These changes are local and have not been deployed. Live SMTP credentials,
production CAPTCHA responses and inbox/spam placement were not exercised.
Success means the staff SMTP server accepted the enquiry; it cannot guarantee
inbox placement or that an entered mailbox exists. Acknowledgement failure after
staff acceptance is logged and does not claim that the lead failed or resend it.
The email policy accepts common ASCII dot-atom local parts and DNS/punycode
domains; it does not implement quoted local parts or SMTPUTF8 mailboxes.

Deduplication covers identical validated form/contact/details on this PHP host
for ten minutes; traffic attribution and CAPTCHA tokens do not affect the key.
PHP's system temporary directory must be writable. Hosts running independent PHP
servers would need shared receipt storage. SMTP and filesystem operations cannot
provide an absolute exactly-once guarantee across process crashes or an SMTP
acceptance whose final response is lost. Receipts are recorded immediately after
confirmed staff acceptance; definite delivery failures release the lock for retry.

For a field change, review the HTML and use `python3 tools/audit-forms.py
--write-rules`, then review/commit the generated rules. Keep browser/server email
policies aligned using `tools/audit-email-validation.py`. For source CSS changes,
run `node tools/build-performance.mjs` and refresh affected CSS/JS content hashes
in the HTML. Upload the generated bundles, shared CSS/JS and complete mail folder
with the HTML so the browser and server policies are deployed together.
