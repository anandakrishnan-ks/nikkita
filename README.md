# Nikki Advisory website

Static HTML, CSS and JavaScript, with PHP for enquiry delivery and Apache
`.htaccess` rules for clean URLs and historical redirects. No build is required.

Live website: [nikkiadvisory.com](https://nikkiadvisory.com/). The current catalog
contains 56 canonical public pages, including nine blog articles, plus the custom
404 page. The repository includes the website source, responsive assets, enquiry
delivery code, SEO tooling and maintenance documentation.

Documentation updated: **27 October 2026**. The latest performance work is a
prepared plan; its proposed changes have not been implemented.

## Layout

```text
web/
├── index.html, about-us.html, contact-us.html, ...
├── accounting-bookkeeping.html
├── business-structuring.html
├── business-support.html
├── company-liquidation.html
├── corporate-compliance.html
├── pro-government-services.html
├── blog/                         # Existing article filenames and structure
├── assets/
│   ├── images/
│   │   ├── brand/                # Logos
│   │   ├── team/                 # People and portraits
│   │   ├── home/                 # Homepage-specific photography
│   │   ├── about/
│   │   ├── contact/
│   │   ├── blogs/                # All blog covers, thumbnails, social images
│   │   │   ├── shared/           # Shared insights banner
│   │   │   └── <article>/
│   │   ├── services/<service>/   # Banner, hero, card and responsive widths
│   │   ├── locations/<country>/<location>/
│   │   ├── business-setup/uae/
│   │   ├── pricing/
│   │   ├── shared/               # Backgrounds, decorations, shared photography
│   │   └── social/               # Site-wide social previews and generator source
│   ├── icons/
│   │   ├── favicons/             # Browser icons and webmanifest
│   │   └── ui/                   # Cursor and decorative navigation star
│   ├── fonts/
│   ├── css/
│   │   ├── pages/
│   │   └── vendor/               # Bootstrap, Swiper, AOS, Line Awesome
│   ├── js/
│   │   ├── pages/
│   │   ├── data/                 # Country calling-code dataset and attribution
│   │   └── vendor/               # Third-party libraries
│   └── mail/                     # Existing PHP endpoint and mail dependencies
└── tools/                        # Audits, maintenance and provenance
```

Store shared photographs once, under the subject they depict. Keep responsive
variants beside their parent image, using `-640`, `-960`, etc. and `-mobile-640`
for the existing phone crops. New blog imagery belongs under
`assets/images/blogs/<article>/`. No local video files are currently used, so an
empty video directory is not included.

Service source files and public URLs are flat, consistent with the other
root-level pages:

| Public URL | Source |
| --- | --- |
| `/accounting-bookkeeping` | `accounting-bookkeeping.html` |
| `/business-structuring` | `business-structuring.html` |
| `/business-support` | `business-support.html` |
| `/company-liquidation` | `company-liquidation.html` |
| `/corporate-compliance` | `corporate-compliance.html` |
| `/pro-government-services` | `pro-government-services.html` |

The `blog/` directory, article filenames, content and public blog URLs remain
unchanged. The removed services overview redirects to the service section on the homepage;
the header dropdown links directly to each service. Older `/services/<service>/` and service `index.html` URLs redirect to
the root-level URLs above. Moved static asset URLs redirect to their new locations; the browser's
implicit `/favicon.ico` request returns the same Nikki icon used in page metadata.
Root Apple touch-icon requests also resolve to the existing branded Apple icon.
All pages, including blogs, declare versioned browser/Apple icons and a manifest;
`.webmanifest` files are served as `application/manifest+json`.
Service navigation uses the root-level URLs above in headers, mobile
menus, footers and page content, including blog articles.

## Hosting

Upload all root HTML files, `config.php`, `.htaccess`, `robots.txt`, `sitemap.xml`,
`feed.xml`, `llms.txt`, and the `assets/` and `blog/` directories into `public_html/`. Use
Apache 2.4+ with `mod_rewrite` and HTTPS enabled. There is no service directory
to upload; the old service folder URLs are redirects only.

Keep `tools/`, editor files and documentation out of production uploads. Local
previews should use an Apache document root pointing at this folder, because a
plain static server does not implement extensionless page URLs or legacy redirects.
The website has no compilation/build step.

## Enquiry delivery

All live forms submit through `assets/js/enquiry-forms.js` to
`assets/mail/send-enquiry.php`. Country selection, validation, reCAPTCHA v3,
submission status and form reset share this handler. Page scripts retain CTA
and form-start tracking.

The complete [form audit](tools/form-audit-report.md) covers 40 page forms and
the shared consultation popup on all 59 HTML pages. Browser and PHP email policies
reject malformed addresses and 64 explicit provider typos, showing a correction
the visitor can choose. They preserve the local part, trim outer whitespace and
lowercase the domain; unfamiliar business domains are accepted without fuzzy
matching. These checks do not prove that a mailbox exists. Email suggestions are
never applied automatically.

`assets/mail/form-rules.json` mirrors required fields, consent checkboxes and
allowed selections for every form. When changing fields, review the forms, run
`python3 tools/audit-forms.py --write-rules`, and commit the reviewed rules with
the HTML. Keep `assets/js/email-validation.js` and
`assets/mail/email-validation.php` aligned using `audit-email-validation.py`.
Both shared form stylesheets load on every page, including pages whose only
form is the runtime popup. Generated page bundles exclude `enquiry-forms.css`;
`node tools/build-performance.mjs` preserves its standalone link.

Every form locks while sending and after confirmed success. The PHP endpoint
also locks identical validated enquiry content and remembers SMTP acceptance
for ten minutes, preventing duplicate staff/customer notifications on retries
and concurrent requests. It keeps only content hashes and timestamps in a private
directory under PHP's system temporary directory, which must be writable. This
uses the existing single-host PHP deployment; multiple independent mail servers
would need shared receipt storage. No database or CRM lead store exists in this
checkout; the accepted staff email remains the enquiry record.

Focused checks (mail and CAPTCHA are local fixtures/mocks):

```sh
python3 tools/audit-forms.py
python3 tools/audit-email-validation.py --php /path/to/php
python3 tools/audit-enquiry-delivery.py --php /path/to/php
python3 tools/audit-form-browser.py --base-url http://127.0.0.1:8765
```

The endpoint requires PHP 8+, cURL, OpenSSL and SMTP access. Its configuration
loads `../nikki-mail-config.php`, or the file specified by `NIKKI_PRIVATE_CONFIG`.
Keep this private file outside `public_html/` with owner-only permissions:

```php
<?php
return [
    'smtp_user' => 'info@nikkiadvisory.com',
    'smtp_password' => 'YOUR_SMTP_PASSWORD',
    'recaptcha_secret' => 'YOUR_RECAPTCHA_V3_SECRET',
];
```

The default SMTP server is `smtpout.secureserver.net`, SSL port 465. Override
`smtp_host`, `smtp_port` and `smtp_encryption` in the private file if the mailbox
uses different settings. The reCAPTCHA key must allow `nikkiadvisory.com`.

The browser starts loading reCAPTCHA when a visitor first types into a form;
opening or focusing a form does not load it. A fresh token is requested only at
submission. Script readiness and token execution each have a 10-second limit,
and the delivery request has a 45-second limit. Failures retain entered details;
an interrupted delivery is reported as unconfirmed and is never retried automatically.

Success still requires the SMTP server to accept the staff enquiry. LiteSpeed
and PHP-FPM finish the JSON response at that point, then send the optional
customer acknowledgement using the same authenticated TLS connection. Other
PHP servers also reuse that connection, with the acknowledgement before the
final response. SMTP connection and command waits are bounded at 10 seconds
(PHPMailer allows twice the command limit for the final DATA response).
The `Server-Timing` response header exposes verification and staff-delivery
durations without including enquiry data. Background response completion uses
the native [PHP-FPM](https://www.php.net/manual/en/function.fastcgi-finish-request.php)
or [LiteSpeed](https://docs.litespeedtech.com/lsws/extapp/php/changelog/) hook when available.

Run the delivery regression test with a PHP 8+ CLI that has cURL and OpenSSL:

```sh
python3 tools/audit-enquiry-delivery.py --php /path/to/php
```

It uses the real bundled PHPMailer against a temporary local TLS SMTP capture,
with fake CAPTCHA and response-finishing hooks. It checks connection reuse,
recipient isolation, acknowledgement failure, rejection and timeout behavior.
No production configuration is loaded and no email leaves the local capture.

## Visitor privacy and consultation components

`assets/js/privacy-consent.js` owns consent state and tracking. It runs before
page scripts and defaults optional categories to off. The essential
`nikki_cookie_consent` cookie/localStorage record lasts 180 days. Google Analytics
loads only with analytics permission. The retained GTM container requires both
analytics and marketing permission, since its published third-party tags cannot
be audited from this checkout. No tracking `noscript` iframe is retained.
Revocation clears known first-party measurement cookies and reloads to remove
executed vendor code; other open tabs receive the change. This follows Google's
[basic consent mode](https://developers.google.com/tag-platform/security/guides/consent?consentmode=basic).
Keep future optional trackers behind `NikkiConsent.allows(category)`; adding a
raw vendor script or iframe to HTML bypasses consent. The existing GTM account
should retain category-specific consent checks as defense in depth.

`assets/js/visitor-components.js` and `assets/css/visitor-components.css` provide
the nonblocking banner, footer preferences dialog and consultation invitation.
They are shared by every HTML page and remain separate from generated theme
bundles. The invitation waits for actual scroll, five seconds and 50% of the
scrollable distance on desktop. Viewports up to 1024px and touch devices use five seconds
and 60%. It waits for the cookie banner to be resolved and for five seconds after
a privacy choice, and avoids interrupting focused forms or open navigation.
Contact, legal and error pages do not trigger the invitation automatically.

The consultation dialog uses the footer's beige (`#f8ecdd`), emerald (`#032d25`)
headings and buttons, and gold accents with the existing Montserrat
and Marcellus fonts, scoped separately from privacy controls, and a compact 820px
desktop layout. On screens wider
than 1024px, its header includes a minimize control and a gold consultation icon
stays above WhatsApp. Closing, minimizing, Escape and backdrop dismissal all
return to that icon; reopening preserves the current page's form entries and
validation state. The icon is available across pages, including during the
automatic invitation cooldown and on pages excluded from automatic prompts.
Manual opening counts as the session's invitation and can be repeated without
waiting for scroll depth or the five-second delay. Mobile/tablet layouts keep
their close control without adding a second floating button. Form entries are
kept only in the current page's DOM, not stored in cookies or browser storage.

`nikki_lead_shown` in sessionStorage limits the invitation to once per session;
`nikki_lead_last_shown` in localStorage gives it a seven-day cooldown. A confirmed
success from **any** shared enquiry form sets `nikki_lead_submitted` and prevents
future automatic invitations in that browser until storage is cleared. These
records contain no form values. Storage failures are handled without breaking
navigation or forms; durable cooldown cannot be guaranteed when storage is blocked.

The consultation form uses the existing country-code dataset, searchable picker,
enquiry handler, reCAPTCHA and PHP delivery endpoint. The picker mounts inside
the dialog, outside its scrolling panel, so search remains within the modal focus
boundary. Mobile layouts use a shorter header, lighter labels and tighter spacing
while keeping 44px touch targets and 16px input text to avoid automatic zoom. Company
name and service are included in the staff enquiry email. CAPTCHA warms on first
form input and executes only on submission. Both dialogs trap focus, restore it on close, preserve
scroll position, support Escape/backdrop close, and respect reduced motion.

Run the focused browser audit against a local server with clean-URL support:

```sh
python3 tools/audit-visitor-components.py --base-url http://127.0.0.1:8765
```

It checks consent and tracking gates, cross-tab revocation, storage fallback,
scroll thresholds, responsive layouts, minimize/reopen behavior, validation, retries, duplicate prevention,
existing form country controls and all page integrations. Mail, reCAPTCHA and
tracking responses are mocked; no real enquiries or analytics are delivered.
Screenshots and the JSON report default to `/tmp/nikki-visitor-audit/`.

## Maintenance and checks

```sh
python3 tools/audit-site.py
python3 tools/audit-seo.py
python3 tools/audit-site.py --base-url https://localhost:9443 --ca-file /path/to/dev-ca.pem
python3 tools/audit-seo.py --base-url https://localhost:9443 --ca-file /path/to/dev-ca.pem
python3 -m pip install Pillow playwright
python3 tools/audit-banner-forms.py --base-url https://localhost:9443
```

The dependency audit cross-checks canonical pages, HTML, CSS imports/backgrounds,
responsive images, JavaScript endpoints, metadata, manifests, fonts and PHP
includes. It reports missing dependencies, duplicate images and unreferenced
files, with explicit allowances for required maintenance and attribution files.
It also checks internal navigation and section IDs using each page's public URL.
With `--base-url`, it requests every internal navigation destination and checks
that the returned HTML matches the intended source file, following redirects.
Use `--json /tmp/site-audit.json` to save its full report outside the website.

The browser audit uses installed Chrome on macOS; pass `--browser /path/to/chrome`
on other systems. It verifies responsive banners and preloads, country search,
keyboard/touch behavior and contact-form submission/reset. CAPTCHA and mail are
mocked; the audit sends no email.
For a local HTTPS server, both CLI audits accept `--ca-file /path/to/dev-ca.pem`.
Use an Apache TLS virtual host when testing the production rules unchanged;
the production `.htaccess` redirects plain HTTP requests to the public origin.
The browser audit accepts local test certificates; use it only against your
development server. HTTP checks exercise the actual Apache `.htaccess` rules.

`tools/banner-assets.json` inventories the retained WebP files and records their
original source paths as provenance. Removed originals are not build dependencies.
`tools/image-source-notes.md` and `assets/js/data/COUNTRY_CODES_SOURCE.md` retain photo
and country-data attribution. `tools/cleanup-report.json` is the historical cleanup record.
`tools/reorganization-report.json` maps every moved file to its current location
and records the routing, reference, visual and functional validation. Historical
source paths in provenance records are intentionally retained as historical data.
`tools/live-audit-report.json` records the public server crawl, confirmed icon
issues and the files to upload for the prepared fixes; it is not a deployment log.

After URL or metadata changes, use `python3 tools/update-seo.py --metadata-only`
to refresh canonical/social URLs, structured-data URLs, sitemap and RSS while
preserving image loading attributes and page presentation. The refresh uses the
root-level service URLs and retains the current blog URLs. It replaces managed
metadata in place, keeping stylesheets and preloads in their existing order.
Run without `--metadata-only` to also maintain image loading/alt attributes.
On macOS, `swift tools/create-social-images.swift` rebuilds the
two social preview images; its required skyline source is retained.

## SEO and AI discoverability maintenance

`tools/seo-config.json` is the source of truth for public business facts, the
56-page canonical catalog, service areas, parent-page relationships, search-title
overrides, curated `llms.txt` links and responsive image sources. Edit it when a
business fact or public route changes, then run `python3 tools/update-seo.py`.
Keep the visible page copy/contact links aligned when business facts change;
the generator manages metadata and entities rather than rewriting editorial copy.
New pages must be added deliberately to this catalog; HTML under private or
maintenance folders is never discovered automatically. Public content and FAQ
answers remain in the HTML rather than a separate SEO-only content copy.

The refresh updates each page in place and generates the existing sitemap and
RSS plus `llms.txt`. Organization and WebSite entities are complete on every
public page, with consistent IDs connecting page, service, breadcrumb, article
and FAQ entities. Existing article publication dates, headlines and corporate
authorship are preserved. FAQ schema is derived from the actual public answers,
including collapsed native details and existing accordions. The same HTML is
available to readers and crawlers. No special AI-only content or client-side
metadata is used. `llms-full.txt` is intentionally omitted because it would
duplicate this already crawlable content and require separate maintenance.

Use `python3 tools/audit-seo.py --json /tmp/nikki-seo-check.json` to verify the
catalog, metadata, headings, image attributes, JSON-LD entity references and FAQ
content, robots rules, sitemap, RSS and llms links. With `--base-url`, the audit
also verifies direct HTTP responses, canonical redirects, private routes, 404
status/noindex handling and versioned-asset cache headers. It complements the
existing dependency and browser audits.

For retained PNG/JPEG sources, `python3 tools/optimize-images.py` (Pillow required)
rebuilds responsive WebP variants without modifying the originals. Follow it
with `python3 tools/update-seo.py` to update page attributes and asset versions.
CSS and JS references use content hashes and can be cached for one year. HTML
revalidates; unversioned images/fonts use a 30-day cache. Use a new image filename
when replacing published imagery and purge the hosting/CDN cache on deployment.
Legacy AOS and Bootstrap JavaScript assets remain available for historical URLs
but no longer load on current pages. Swiper and counter libraries load only on
the homepage, where their components are used. reCAPTCHA loads on first form input;
fresh token generation and the existing server verification remain at submission.

The complete implementation report and external setup steps are in
`tools/seo-audit-report.md`; `tools/seo-audit-report.json` records local validation.
Do not upload the `tools/` directory. Search Console and Bing verification must
use real account-provided DNS records or verification files; no placeholder
verification values are shipped. Preserve any existing verification records
when deploying, submit `https://nikkiadvisory.com/sitemap.xml`, then inspect
representative pages and rerun the public PageSpeed audit after upload.

## Performance improvement plan

The [performance plan](tools/performance-plan.md) records the analysis, priorities,
affected files, validation steps and acceptance criteria. The
[saved baseline](tools/performance-baseline-2026-10-27.json) contains extracted
results from the [PageSpeed report](https://pagespeed.web.dev/analysis/https-nikkiadvisory-com/m4tk0k97fl?form_factor=desktop)
run on **27 October 2026 at approximately 11:06 AM IST**, plus subsequent live
resource checks and local browser observations.

| Lighthouse category | Desktop baseline | Mobile baseline |
| --- | ---: | ---: |
| Performance | 89 | 79 |
| Accessibility | 93 | 97 |
| Best Practices | 100 | 100 |
| SEO | 100 | 100 |

These are saved homepage laboratory results, not scores for every page. The report
does not have sufficient real-user data. Performance improvements remain pending;
the baseline website source is preserved in
[commit 5427d47](https://github.com/anandakrishnan-ks/nikkita/commit/5427d478b12edf09f9cf8cdc539bc024ad6b69c7).

Implementation priorities are:

1. Reproduce and fix the desktop hero/header layout shift.
2. Reduce the CSS that blocks the first screen, preserving responsive and
   interactive states.
3. Optimize delivery of the existing fonts and icons.
4. Improve responsive image selection, compression and below-screen loading.
5. Validate appearance, menus, carousel controls, forms and other interactions
   across device sizes and representative page templates.

Preserve the current design, typefaces, photography, responsive layouts and
functionality. Keep changes small and compare screenshots and behavior after
each batch. The target is **at least 91 in every one of three fresh homepage
PageSpeed runs per device**, aiming for a median of **95 or better**, while
preserving or improving Accessibility, Best Practices and SEO. Extend validation
to representative public landing pages before completing the broader rollout.

The pre-performance dependency check found no missing dependencies, duplicate
images or broken internal links. It currently reports the two performance
planning files above as unreferenced because they have not been added to its
maintenance allowlist. The SEO audit passed for all 57 canonical public pages.
These checks do not establish that the proposed optimizations are implemented
or that their target scores have been achieved. Keep the planning files in Git;
exclude them with the rest of `tools/` from production uploads.
