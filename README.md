# Nikki Advisory website

Nikki Advisory's business setup and advisory website for the UAE, Saudi Arabia
and Bahrain. It uses static HTML, CSS and JavaScript, a PHP enquiry endpoint, and
Apache rules for clean URLs, redirects and caching.

- Website: [nikkiadvisory.com](https://nikkiadvisory.com/)
- Repository: [anandakrishnan-ks/nikkita](https://github.com/anandakrishnan-ks/nikkita)
- Documentation updated: **6 November 2026**

This README describes the current repository. Publishing a Git commit and
uploading the website to its PHP host are separate steps; production deployment
and live email delivery must be verified on the host.

## Current website

The repository contains **61 canonical public pages**, including **12 blog
articles**, plus the custom `404.html`: **62 production HTML pages in total**. All pages
include shared privacy and consultation components. There are **40 embedded
page forms** and one shared popup form definition, all using the same submission
endpoint.

`index.html` serves the homepage with the New Year intro (`assets/new-year/`). To
retire it, delete the two marked "New Year intro" blocks in `index.html`. The
Christmas edition is archived in `index-xmas.html` and `assets/christmas/`; Apache
blocks it and `index-old.html` from public requests. See the
[Christmas notes](tools/christmas-preview.md). `index-diwali.html` remains a noindex preview.

| Area | Public pages | Included content |
| --- | ---: | --- |
| Company | 3 | Homepage, About and Contact |
| Market setup | 3 | UAE business setup, Saudi Arabia and Bahrain |
| UAE jurisdictions | 22 | Mainland, free-zone and offshore setup pages |
| Corporate services | 7 | Services overview and six service detail pages |
| Pricing | 6 | Overview, UAE mainland/free-zone/offshore, Saudi Arabia and Bahrain |
| Insights | 17 | Main and country blog listings, twelve articles and the Rules & Regulations hub |
| Policies | 3 | Privacy, terms, refund and cancellation policies |

The latest article source is
[blog/uae-product-registration.html](blog/uae-product-registration.html),
with its cover variants and social image under
`assets/images/blogs/uae-product-registration/`. The complete route catalog
and public business facts live in [tools/seo-config.json](tools/seo-config.json).

The site includes responsive navigation and business-setup menus, a homepage
carousel, service and pricing pages, searchable phone country codes, email enquiry
delivery, cookie preferences, and a consultation popup. The popup uses beige
`#f8ecdd`, emerald `#032d25` headings and buttons, gold accents, and the existing
Montserrat and Marcellus fonts.

## Repository layout

```text
web/
├── index.html, about-us.html, contact-us.html, services.html, ...
├── index-copy.html               # Saved standard homepage; blocked on the public site
├── index-old.html                # Homepage before the Christmas edition; blocked on the public site
├── index-xmas.html               # Original Christmas preview
├── index-diwali.html             # Noindex seasonal preview
├── blog/                         # Twelve article sources
├── assets/
│   ├── css/
│   │   ├── style.css, responsive.css, site.css
│   │   ├── pages/                # Maintained page-specific styles
│   │   ├── fonts/                # Local font-face declarations
│   │   ├── vendor/               # Original theme/vendor styles
│   │   ├── optimized/            # Generated, committed CSS bundles
│   │   ├── enquiry-forms.css     # Shared form controls and feedback
│   │   └── visitor-components.css # Cookie and consultation UI
│   ├── js/
│   │   ├── pages/                # Page interactions and CTA tracking
│   │   ├── data/                 # Country codes and attribution
│   │   ├── vendor/               # Retained third-party libraries
│   │   ├── business-setup-menu.js
│   │   ├── privacy-consent.js
│   │   ├── visitor-components.js
│   │   ├── email-validation.js
│   │   └── enquiry-forms.js
│   ├── mail/                     # PHP validation, rules, templates, PHPMailer
│   ├── fonts/                    # WOFF2 fonts, icon subsets and licenses
│   ├── images/                   # Subject-based source and responsive imagery
│   └── icons/                    # Favicons, webmanifest and UI assets
├── config.php                    # Loads private mail configuration
├── .htaccess                     # Routing, caching and access rules
├── robots.txt, sitemap.xml, feed.xml, llms.txt
└── tools/                        # Development tools, audits and provenance
```

Store shared photographs once, under their subject. Keep responsive variants
beside the parent image, including existing `-640`, `-960` and `-mobile-640`
conventions. New article imagery belongs under `assets/images/blogs/<article>/`.
Keep font licenses and country-data attribution with their assets.

## URLs and navigation

Public pages use extensionless URLs. The services overview is available at
`/services`; the homepage also has a `#services` section. Service detail sources
and routes are flat:

| Public URL | Source |
| --- | --- |
| `/services` | `services.html` |
| `/accounting-bookkeeping` | `accounting-bookkeeping.html` |
| `/business-structuring` | `business-structuring.html` |
| `/business-support` | `business-support.html` |
| `/company-liquidation` | `company-liquidation.html` |
| `/corporate-compliance` | `corporate-compliance.html` |
| `/pro-government-services` | `pro-government-services.html` |

Some canonical jurisdiction URLs intentionally differ from source filenames:

| Public URL | Source |
| --- | --- |
| `/dafza-company-formation` | `dafza.html` |
| `/dmcc-company-formation` | `dmcc.html` |
| `/dubai-silicon-oasis-company-formation` | `dubai-silicon-oasis.html` |
| `/dubai-south-company-formation` | `dubai-south.html` |
| `/shams-company-formation` | `shams.html` |

`.htaccess` preserves old `.html`, service-folder, article and asset URLs through
redirects. `/pro-services` redirects to `/pro-government-services`, and `/kizad`
redirects to `/kezad-company-formation`. Missing pages use `404.html` while retaining
HTTP 404. Root favicon and Apple icon requests resolve to the branded icons.

## Local setup and hosting

The committed HTML and generated assets can be deployed directly. Node and Python
are development dependencies; the production host needs Apache 2.4+ with
`mod_rewrite`, HTTPS, PHP 8+, cURL, OpenSSL and outbound SMTP access. Apache's
optional header and compression modules enable the corresponding `.htaccess`
cache and compression rules. PHP's temporary directory must be writable for
submission deduplication.

For development tooling, use Node **22.19 or later**, npm and Python 3:

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r tools/requirements-performance.txt
npm --prefix tools/performance ci
```

The pinned Python dependencies support image generation, font subsetting and
Playwright audits. Browser audits default to installed Google Chrome on macOS;
pass `--browser /path/to/chrome` on other systems. PHP audits accept the PHP CLI
path through `--php`.

Point an Apache or MAMP document root at this repository for a full local preview.
Use an HTTPS virtual host when exercising the unchanged production rules: plain
HTTP redirects to `https://nikkiadvisory.com`. A plain static preview can show
individual HTML files but does not exercise PHP, clean URLs or Apache redirects.
Use mocked CAPTCHA/mail browser audits for local form checks.

For production, upload all root HTML files, `config.php`, `.htaccess`,
`robots.txt`, `sitemap.xml`, `feed.xml`, `llms.txt`, and the complete `assets/`
and `blog/` directories into `public_html/`. Include generated CSS, local fonts,
shared popup/form assets and all PHP rule files in the same upload. Keep `tools/`,
`.git/`, `.venv/`, `node_modules/`, editor files and documentation out of uploads.

There is no production compilation step. Rebuild the committed CSS assets locally
when their maintained sources change, using the workflow below.

## Styles, fonts and generated assets

The current CSS build produces **42 bundles for 62 HTML pages**. Edit maintained
source styles, not `assets/css/optimized/`. Source order, page assignments and
font variants are recorded in `tools/performance-config.json`.

`tools/build-performance.mjs` scans public HTML and application JavaScript,
removes unused selectors from generic theme/vendor styles, minifies CSS, rebases
asset URLs and preserves page-specific rules. It writes generated bundles,
updates their HTML links and font preloads, and records the output in
`tools/performance-assets.json`.

Montserrat and Marcellus are served locally using the declarations and provenance
in `assets/css/fonts/` and `tools/font-sources.json`. Smaller Line Awesome WOFF2
subsets retain the original glyphs; `tools/icon-subsets.json` records them.
`enquiry-forms.css` and `visitor-components.css` stay separate from generated
bundles and load on every page, including pages whose only form is the popup.

After source CSS changes:

```sh
node tools/build-performance.mjs
python3 tools/update-seo.py --metadata-only
```

The second command refreshes metadata and content-versioned CSS/JS references.
After adding icons, run `python3 tools/subset-icons.py` before the CSS build.
When adding a public page, register it in both `tools/seo-config.json` and
`tools/performance-config.json` before regenerating outputs. Review and commit
the source changes, generated assets, HTML and generated configuration together.

## Regulatory updates

Edit [tools/regulatory-updates.json](tools/regulatory-updates.json) and run
`python3 tools/update-regulatory-updates.py` to regenerate the updates in
`rules-and-regulations.html` and the linked homepage list in `index.html`.
Each update covers a regulation Nikki Advisory
has posted about on LinkedIn. Record the original post in `linkedinPostUrl`
and direct official webpages in `references`.
Use an optional `relatedArticle` with a `label` and `url` for a Nikki Advisory
blog post. A section anchor can link directly to the relevant part of the
article.
Use `effectiveDate` for an ISO date or `effectiveTiming` for wording such as
“180 days after gazette publication”. Use `publicationLabel` for an
announcement date. The page shows all country sections by default in the order
Saudi Arabia, UAE and Bahrain, with the newest updates first within each
section. The country buttons filter the sections. The flags use
[Flagpedia’s public-domain artwork](https://flagpedia.net/download).
Use `cardSummary` for the short card copy and `cardImage` for a matching
image name. Images use 480px and 800px WebP variants in
`assets/images/regulatory/`. For square infographics, use `cardInfographic`
with the original `file` in that directory, its pixel `size` and `alt` text.
The `businessImpact` text appears below the image
under What to do next. The Details & official sources panel contains the
full summary and official links. The issuing authority, dates,
LinkedIn link and any related blog follow on the card.

## Enquiry forms and email delivery

Every enquiry form submits through `assets/js/enquiry-forms.js` to
`assets/mail/send-enquiry.php`. The shared handler owns country selection,
validation, reCAPTCHA v3, submission messages, button locking and form reset.
[The form audit](tools/form-audit-report.md) lists all 40 page forms and the shared
popup, including their additional required fields.

Browser and PHP email checks reject malformed addresses and 64 explicit domain
typos for Gmail, Outlook, Hotmail, Yahoo and iCloud. A likely typo displays a
suggestion such as “Did you mean visitor@gmail.com?”; only an explicit visitor
action applies it. Custom business domains remain accepted without fuzzy domain
matching. Normalization trims outer whitespace, lowercases the domain and
preserves the local part. This validates address syntax and known typos, not
mailbox existence or ownership; quoted local parts and SMTPUTF8 mailboxes are
outside the current policy.

`assets/mail/form-rules.json` mirrors required fields, consent and available
selections. After changing a form, review its markup, run
`python3 tools/audit-forms.py --write-rules`, then review and commit the resulting
rules. Keep `assets/js/email-validation.js` and
`assets/mail/email-validation.php` aligned using the email validation audit.
All field validation completes on the server before CAPTCHA verification or SMTP.

Every form locks while sending and after confirmed success. Server file locks
and ten-minute receipts prevent duplicate notifications for identical validated
form/contact/details on the same PHP host. Receipts contain hashes and timestamps,
not contact details or message bodies. Independent PHP hosts would need shared
receipt storage. No database or CRM lead store exists in this checkout; accepted
staff email is the enquiry record.

### Private mail configuration

`config.php` reads hosting environment variables and optionally a private PHP
array from `../nikki-mail-config.php`, outside `public_html/`. Set
`NIKKI_PRIVATE_CONFIG` to use a different private file. Keep that file out of Git
and grant only the permissions needed by the PHP process.

```php
<?php
return [
    'smtp_user' => 'info@nikkiadvisory.com',
    'smtp_password' => 'YOUR_SMTP_PASSWORD',
    'recaptcha_secret' => 'YOUR_RECAPTCHA_V3_SECRET',
];
```

| Setting | Environment variable | Default |
| --- | --- | --- |
| SMTP host | `NIKKI_SMTP_HOST` | `smtpout.secureserver.net` |
| SMTP port | `NIKKI_SMTP_PORT` | `465` |
| Encryption | `NIKKI_SMTP_ENCRYPTION` | `ssl`; use `tls` for STARTTLS |
| SMTP user | `NIKKI_SMTP_USER` | `info@nikkiadvisory.com` |
| SMTP password | `NIKKI_SMTP_PASSWORD` | Required |
| Staff recipient | `NIKKI_MAIL_TO` | `info@nikkiadvisory.com` |
| reCAPTCHA secret | `NIKKI_RECAPTCHA_SECRET` | Required |

Private-file keys such as `smtp_host`, `smtp_port`, `smtp_encryption` and
`mail_to` override the corresponding environment/default settings. The reCAPTCHA
site key must permit `nikkiadvisory.com`; server checks include hostname, action
and score. Preserve the existing mailbox and reCAPTCHA configuration on deployment.

The browser loads reCAPTCHA on first form input and requests a fresh token only
at submission. Script readiness and token execution each have a ten-second limit;
the delivery request has a 45-second limit. Failures retain entries, and interrupted
requests are reported as unconfirmed without automatic retries.

Success requires staff SMTP acceptance. PHP-FPM and LiteSpeed can finish the JSON
response before sending the optional customer acknowledgement on the same SMTP
connection. Other PHP servers send the acknowledgement before finishing the
response. Staff delivery failure reports an error; acknowledgement failure after
staff acceptance is logged without resending the lead. SMTP waits are bounded,
and `Server-Timing` exposes verification/delivery durations without enquiry data.
SMTP acceptance does not establish inbox placement, and SMTP/filesystem operations
cannot guarantee exactly-once delivery across every process or network failure.

## Privacy and consultation popup

`assets/js/privacy-consent.js` owns consent and tracking. Optional categories
start disabled. The `nikki_cookie_consent` cookie/localStorage record lasts
180 days. Google Analytics requires analytics permission; the retained GTM
container requires both analytics and marketing permission. Revocation clears
known measurement cookies and reloads to remove executed trackers; other open
tabs receive the change. Keep future optional tracking behind
`NikkiConsent.allows(category)` and retain category checks inside the GTM account.

`assets/js/visitor-components.js` provides the cookie banner, footer preference
dialog, consultation invitation and desktop launcher. The popup uses a compact
820px desktop layout, beige surfaces and emerald headings/buttons. It preserves
44px touch targets and 16px mobile input text. Country search stays inside the
modal's focus boundary; dialogs support keyboard focus, Escape, backdrop close,
scroll restoration and reduced motion.

The popup pairs a Museum of the Future photo with concise “next step”
copy. Its left panel uses deeper sand `#d8c2a6`, blending the photo into a warm
background with dark, readable text; the form retains footer beige `#f8ecdd`.
Company name is required alongside name, email, phone and service, in both the shared form
markup and the server's `consultation-popup` rules; the message remains optional.

The automatic invitation waits five seconds and requires actual scroll beyond
50% of scrollable distance on desktop, or 60% on screens up to 1024px and touch
devices. It waits for the cookie banner to be resolved, allows five seconds after
a privacy choice, and avoids interrupting focused forms or open navigation.
Contact, policy, error and noindex pages are excluded from automatic invitations.

The submit button reads “Get Enquiry”. Desktop visitors can open, minimize and
reopen the popup using the envelope icon labelled “Get Enquiry” above WhatsApp.
Closing preserves the current page's entries and validation
state in the DOM. Mobile/tablet layouts use the close control without a second
floating launcher. Entries are not stored in cookies or browser storage.

| Record | Purpose |
| --- | --- |
| `nikki_lead_shown` in sessionStorage | One automatic invitation per session |
| `nikki_lead_last_shown` in localStorage | Seven-day automatic invitation cooldown |
| `nikki_lead_submitted` in localStorage | Suppress future automatic invitations after any successful shared form |

These records contain no form values. Manual desktop reopening remains available
during cooldowns and on excluded pages. Storage failures do not break navigation
or forms, but durable cooldowns depend on storage being available.

## SEO, content and caching

`tools/seo-config.json` is the source of truth for the 61-page canonical catalog,
public business facts, page relationships, search titles, curated `llms.txt` links
and responsive image sources. Visible content and FAQ answers stay in the HTML.

After content, route or business-fact changes:

```sh
python3 tools/update-seo.py --metadata-only
python3 tools/audit-seo.py --json /tmp/nikki-seo-check.json
```

Run `update-seo.py` without `--metadata-only` when also maintaining image
loading/alt attributes. The generator refreshes canonical/social metadata,
connected JSON-LD entities, `sitemap.xml`, RSS `feed.xml`, `llms.txt` and CSS/JS
content hashes. Article dates and corporate authorship are preserved; FAQ schema
comes from visible answers. `llms-full.txt` is intentionally omitted to avoid
duplicating public HTML.

`python3 tools/optimize-images.py` rebuilds configured WebP derivatives from
retained PNG/JPEG sources. On macOS, `swift tools/create-social-images.swift`
exports the five social formats from the reviewed image-generation masters.
Keep new article image variants,
metadata and listing entries aligned with the public route catalog.

Apache rules make HTML/text/XML revalidate, give content-versioned CSS/JS a
one-year immutable cache, unversioned CSS/JS a seven-day cache, and images/fonts
a 30-day cache. Use new filenames for replaced imagery and purge hosting/CDN
caches when publishing. Preserve existing Search Console/Bing verification, and
submit `https://nikkiadvisory.com/sitemap.xml` after relevant changes.

## Social sharing images

The site-wide artwork uses ivory white, footer beige, gold and a warm Dubai
skyline. New filenames replace the previous green design in Open Graph and
Twitter card tags; the older OG/square URLs also serve the new artwork for
compatibility. Article-specific cover images remain in place.

All exports are JPEGs in `assets/images/social/`, with sRGB colour and no alpha.
The landscape card uses the approximately 1.91:1 link-preview shape described in
[LinkedIn's sharing guidance](https://www.linkedin.com/help/linkedin/answer/a521928).

| Export filename | Dimensions | Intended use |
| --- | --- | --- |
| `nikki-advisory-og-beige-gold-20261106.jpg` | 1200 × 630 | Primary website link preview |
| `nikki-advisory-x-beige-gold-20261106.jpg` | 1200 × 600 | X large-image card, 2:1 |
| `nikki-advisory-square-beige-gold-20261106.jpg` | 1200 × 1200 | Square OG fallback and posts |
| `nikki-advisory-feed-beige-gold-20261106.jpg` | 1080 × 1350 | Portrait feed posts, 4:5 |
| `nikki-advisory-story-beige-gold-20261106.jpg` | 1080 × 1920 | Stories and status uploads, 9:16 |

Feed/story exports are upload assets; the site's metadata selects the landscape,
X and square versions for link previews. Existing social posts may retain cached
previews until the platform re-scrapes the URL after deployment.

Creative artwork was made with the built-in `image_gen` tool. Exact prompts are
in `tools/social-image-prompts.json`, reviewed masters in
`tools/social-image-masters/`, and output dimensions in
`tools/social-image-exports.json`. The Swift exporter only resizes and trims a
narrow edge to match each exact ratio; it does not stretch the design or recreate
the former green layout. Keep these tooling sources outside production uploads.

## Diwali homepage preview

`index-diwali.html` loads the standalone `assets/css/diwali.css` and
`assets/js/diwali.js` layer. It retains `noindex, nofollow` and the homepage
canonical. `index-copy.html` archives the homepage from before the Diwali edition.

Open `/index-diwali` (`/index-diwali.html` on a static server) for the preview.
The greeting uses the footer's beige
`#f8ecdd`, emerald text `#032d25`, gold `#d3b184` and Montserrat body text.
“Happy Diwali” uses Great Vibes calligraphy in both the loader and banner: a self-hosted, 6 KB
greeting-only WOFF2 in `assets/diwali/`, with its SIL Open Font License alongside.
The font comes from [Google Fonts](https://github.com/google/fonts/tree/main/ofl/greatvibes);
visitors make no external font requests. The existing dark-text logo variant
`logo-600.webp` stays legible against the light background.

The opening lasts about 7.2 seconds including its fade. One large multicolour
chrysanthemum burst leads the animation before “Happy Diwali” appears, followed
by four smaller staggered fireworks. The logo is enlarged to 220–280px (180px
in short landscape viewports). The greeting stays visible until the page reveal.
Reduced motion skips all fireworks. Only Skip, Escape outside the
cookie UI, a click/tap on the overlay surface, or its timer dismiss it. Cookie
clicks and keys are isolated from the greeting; consent logic and storage are
unchanged. By default the cookie banner waits until the greeting finishes or is
skipped. This uses a temporary CSS visibility class, not consent state or the
shared banner's `hidden` attribute. Returning visitors and sessions that have
already seen the greeting retain the normal cookie-banner behavior.

With `DEFER_COOKIE_BANNER = false`, the banner stays above the greeting instead;
Accept, Reject, preferences, Tab and Escape within cookie controls never close,
restart or pause the greeting. Preferences retain their own focus and scroll
handling even if the greeting's timer finishes behind them.

The preview uses the standard homepage's section backgrounds, navigation colors,
business typography and portrait styling. Festive accents use the footer's beige
`#f8ecdd` and gold. The “Happy Diwali” banner message sits directly on the image,
left-aligned above the main content. The earlier arched diya artwork sits to the
left of the message at 44px wide on mobile and 60px on larger screens, with its
gentle flame animation. The group has no background card or border.
The whole group stays visible for eight seconds after the opening finishes or
is skipped, then fades out and is removed together. Returning visitors who
skip the opening via the session rule get the eight-second banner immediately.
The group adapts to mobile without overlapping the business content; its removal
does not move the page or take focus. Business copy, links, forms and imagery are unchanged.

Section and enquiry headings retain their clean original design: no diya icons
or image-banner badges are added. Hero bokeh (seven dots, three on mobile),
a header gold hairline and CTA hover glow complete the treatment. Decorations
stay out of flow and do not change layout. The small hero diya's flame flickers
gently; the lamp stays still. Reduced motion uses a three-second static opening;
the on-page greeting, particles, header decoration and CTA glow are hidden.

Configuration is at the top of `assets/js/diwali.js`:

| Constant | Default | Purpose |
| --- | --- | --- |
| `ENABLE_DIWALI_THEME` | `true` | Master effects switch |
| `DIWALI_WINDOW` | `2026-11-05` to `2026-11-12`, `Asia/Kolkata` | Inclusive festival window in IST; effects stop outside it |
| `FREQUENCY` | `'session'` | Play once per browser session; `'page'` replays on each page load |
| `SESSION_KEY` | `'nk_diwali_seen_2026'` | Session-only greeting marker; contains no visitor details |
| `DEFER_COOKIE_BANNER` | `true` | Show the cookie banner after the opening; `false` allows independent coexistence above it |
| `DURATION` | `6800` | Opening animation duration in milliseconds, followed by a 400ms fade |
| `BANNER_GREETING_DURATION` | `8000` | Banner greeting visibility in milliseconds after the opening; the entire group fades out together |
| `FESTIVE_TOUCHES` | All four options `true` | `pageEdition` enables the timed banner; `heroLights`, `headerHairline` and `ctaGlow` control the smaller accents |

The master switch and date window disable both the opening and all on-page
touches. Set all `FESTIVE_TOUCHES` options to `false` to keep only the opening.

To replay during review, clear that sessionStorage key or use a fresh browser
session. When storage is blocked, the greeting still works but the session limit
cannot persist. Outside the date window, adjust the constants deliberately for
review. After editing the effect assets, refresh their content-hash query strings
in `index-diwali.html`.

Run the focused browser check with the development dependencies installed:

```sh
python3 tools/audit-diwali.py --base-url http://127.0.0.1:8765
```

It checks the original/copy relationship, responsive decoration geometry and
cleanup, session/date gates, keyboard/touch dismissal, reduced motion, all four
cookie/overlay combinations, and independent cookie events and preferences.
Reports and screenshots go to `/tmp/nikki-diwali-audit/`; external requests are
blocked. The canvas reuses a capped object pool: regular bursts stay within 120
particles on desktop or 60 on mobile; the large opening burst uses 288 or 144. Its DPR
cap is 2, and it pauses when the document is hidden. The combined effect CSS/JS
is below 15 KB gzipped, plus the 6 KB greeting font; no animation library is added.
Fireworks mix gold, rose, violet, teal, blue and coral; colours are configured in
`FIREWORK_COLORS` independently of the beige and emerald website palette.

The backup and preview stay outside the public SEO and performance catalogs.
Apache returns 404 for `/index-copy` and `/index-copy.html`. The CSS builder keeps
the seasonal stylesheet separate from the homepage bundles. The audit command
above was used while the Diwali edition was the active homepage.

## Checks and audit tools

Run commands from the repository root with the development environment active.

| Check | Command |
| --- | --- |
| Dependencies, navigation and unused files | `python3 tools/audit-site.py --json /tmp/nikki-site-audit.json` |
| Metadata, schema, sitemap, RSS and llms | `python3 tools/audit-seo.py --json /tmp/nikki-seo-check.json` |
| Every form's required fields and choices | `python3 tools/audit-forms.py` |
| Browser/server email policy parity | `python3 tools/audit-email-validation.py --php /path/to/php` |
| PHP delivery against local TLS SMTP | `python3 tools/audit-enquiry-delivery.py --php /path/to/php` |
| Every page form on desktop/mobile | `python3 tools/audit-form-browser.py --base-url https://localhost:9443` |
| Consent, popup and shared integrations | `python3 tools/audit-visitor-components.py --base-url https://localhost:9443` |
| Banners, country picker and contact form | `python3 tools/audit-banner-forms.py --base-url https://localhost:9443` |

The dependency and SEO audits accept `--base-url` for served-route checks and
`--ca-file /path/to/dev-ca.pem` for local HTTPS certificates. The dependency
audit also reports unused files and can exit nonzero for development artifacts,
including `.git/` and local dependencies; inspect its report separately for
missing runtime dependencies and broken links.

Form and visitor browser audits mock mail, CAPTCHA and tracking. The delivery
audit uses the real bundled PHPMailer with a temporary local TLS SMTP capture,
fake CAPTCHA and fake response-finishing hooks. It loads no production mail
configuration and sends no external email. Production inbox delivery remains a
separate hosting check. Browser reports/screenshots default to `/tmp/nikki-form-audit/`
and `/tmp/nikki-visitor-audit/`.

For visual comparisons and repeated desktop/mobile Lighthouse measurements:

```sh
python3 tools/audit-performance-ui.py --before https://before.example --after https://after.example --quick
node tools/audit-performance.mjs --url https://your-preview-origin --runs 3 --representative
```

The Lighthouse tool saves individual reports and a summary under
`/tmp/nikki-lighthouse/`; representative routes supplement repeated homepage runs.
These are laboratory measurements, not real-user performance or a hosted
PageSpeed result. The archived [27 October baseline](tools/performance-baseline-2026-10-27.json)
recorded homepage Performance scores of 89 desktop and 79 mobile. The original
[performance plan](tools/performance-plan.md) is historical context: generated
CSS, local fonts/icon subsets, responsive imagery and audit tooling are now
implemented in the repository. Current production scores and the plan's targets
require fresh measurements after deployment.

Historical SEO, cleanup, routing and live-crawl reports remain in `tools/` as
provenance. They record the scope and time of their own audits, rather than the
current deployment state. Keep reports and development dependencies out of
production uploads.
