# Blueprint baseline audit — 14 Dec 2026

Source brief: *NIKKI Advisory — Digital Visibility & Lead Generation Implementation Plan* (Dec 2026).
Scope of this pass: everything verifiable from the repository and the public site, without Search Console, GA4,
LinkedIn or inbox access. Those are listed under **Blocked on NIKKI** and are still required for a full Phase 1 baseline.

Method: `tools/audit-seo.py` on the working tree, targeted greps across 58 root pages + 13 articles, and HTTP status
checks against `https://nikkiadvisory.com` on 14 Dec 2026.

---

## 1. Where the site already meets the blueprint

| Blueprint item | Evidence |
|---|---|
| §5 Crawl/indexation | `audit-seo.py`: 0 errors, 0 warnings; 62 sitemap URLs; robots.txt blocks `/tools/`, `/assets/mail/`, config |
| §5 Canonical & duplication | `http→https`, `www→apex`, trailing slash and `.html` all 301 to the clean URL (verified live) |
| §5 Site architecture | Max click depth 2; 6,903 internal links; BreadcrumbList on 61 pages; 0 broken links |
| §5 Structured data types | Organization/WebSite on 62 pages, BlogPosting 13, Service 31, consistent `@id` entity graph |
| §5 Security & forms | HTTPS; reCAPTCHA v3 (min score 0.5) + honeypot + duplicate-submission lock; privacy-policy notice on forms |
| §8.2 Short form | Name, phone, email, market selector (UAE / Saudi / Bahrain / Other / Not sure), message |
| §8.2 Acknowledgement | Enquirer receives an acknowledgement email after the staff email is accepted by SMTP |
| §11 Conversion event | `generate_lead` pushed to dataLayer on successful submit (consent-gated) |
| §11 Consent | GA4 `G-4BPSQ0WML5` + GTM `GTM-MDLWDKW8` load only after consent (Consent Mode v2 defaults to denied) |
| §16 Guardrails | No "guaranteed approval", "100% success" or fabricated testimonials found; ownership claims are qualified ("for eligible…") |
| §13 Draft deliverables | `SEO-Workbench.xlsx`: Keyword Database (40), Competitor Analysis (8), Backlink Prospects (22), 90-Day Calendar (16) |

## 2. Issue register

Severity: **H** = blocks measurement / misrepresents content to search engines · **M** = weakens conversion or trust · **L** = hygiene.

| # | Sev | Blueprint | Issue | Evidence | Recommended fix | Owner | Status |
|---|---|---|---|---|---|---|---|
| 0 | H | §11, §14 | `generate_lead`, `form_start` and `cta_click` never reached GA4 for visitors who accept analytics only | They were sent as `dataLayer.push({event})` objects. On 14 Dec a test page showed `gtag.js` sends `gtag('event')` calls and drops those objects; GTM loads only with marketing consent too | One `NikkiConsent.track()` in `privacy-consent.js`: `gtag('event')` for GA4, plus the object push for GTM tags | Developer | **Fixed in code 14 Dec**: deploy, then confirm in GA4 Realtime |
| 0b | H | §8.3, §11 | Every Submit click fired `generate_lead` on 21 mainland/free-zone pages, including invalid ones, and auto-labelled leads `qualified_intent` | `mainland.js` loads before `enquiry-forms.js` (both `defer`), so its submit handler ran before validation | Removed it; `generate_lead` now fires once, only after the server accepts the enquiry | Developer | **Fixed 14 Dec** (browser-tested: 2 invalid tries → 0 events; valid → 1) |
| 1 | H | §11, §14 | Phone, email and WhatsApp clicks and form starts are not tracked. Only form completions are. | No click listeners for `tel:`/`mailto:`/`wa.me` in `assets/js/`; 134 tel + 214 mailto + floating WhatsApp links | `contact_click {contact_method, link_area}` in `site.js`; `form_start` on all 37 forms in `enquiry-forms.js` | Developer | **Fixed 14 Dec**: register the events and custom dimensions in GA4 (see §5) |
| 2 | H | §5 Structured data | FAQPage schema contains non-FAQ UI text on 14 pages | "Jump to a section" (privacy, terms, refund) and "Details & official sources" (rules-and-regulations) marked as Questions; trailing " +" / " −" on question names on 10 pages | `faq_entries()` in `update-seo.py` only takes accordions inside FAQ blocks and drops `aria-hidden` icons; `audit-seo.py` now requires every question to end in "?" | Developer | **Fixed 14 Dec** (FAQPage 50 → 46; audit 0/0) |
| 3 | H | §8.3 | No lead register or status tracking. Leads exist only as emails to `info@` | `send-enquiry.php` persists only a dedupe timestamp | Decide the register (Sheet / CRM) and owner; optionally BCC/forward to it | NIKKI + Developer | Needs decision |
| 4 | M | §5 Status codes | 8 articles removed after ~4 days live now return 404 | `blog/adgm-vs-difc`, `uae-mainland-vs-free-zone`, `dubai-business-setup-cost`, … (live 404) | If they return at the same URL after review → leave 404. If not → 301 each one to its nearest service page | NIKKI decision | Needs decision |
| 5 | M | §5 Duplication | Old homepage copies are live and indexable | `/index-old`, `/index-xmas` → 200, `index, follow` (canonical → `/` mitigates) | `X-Robots-Tag: noindex` via `.htaccess`, or remove from the server | Developer | **Fixed in `.htaccess` 14 Dec**: after deploy, check with `curl -I` |
| 6 | L | §5 Duplication | Email-signature pages are live with no robots directive | `/signature`, `/signature-nikita` → 200 | Same `X-Robots-Tag: noindex` rule | Developer | **Fixed in `.htaccess` 14 Dec**: after deploy, check with `curl -I` |
| 7 | M | §8.1 | Mega-menu CTA reads "Plan your UAE business" on Saudi and Bahrain pages | Present on 13 Saudi/Bahrain pages and articles (e.g. `saudi-arabia.html`) | Make it neutral ("Plan your GCC business") or label it per section | NIKKI copy approval | Needs approval |
| 8 | M | §4, §6 | No named author or reviewer on any article | All 13 BlogPosting `author` = Organization; no reviewer line | Add a Person author/reviewer once verified bios exist | NIKKI (bios) + Developer | Blocked |
| 9 | M | §6, §10 | Regulatory articles rarely cite primary sources | 3 official links across 13 articles (uaelegislation.gov.ae, wam.ae, pr.gov.sa) | Per-article source pass: authority, effective date, link. Needs NIKKI review before publishing | Content lead + NIKKI | Open |
| 10 | L | §8.3 | Campaign attribution is partial | Form captures `utm_source` (or the referrer) + the landing URL; medium and campaign are not stored as separate fields | Add `utm_medium` / `utm_campaign` hidden fields and print them in the staff email | Developer | **Fixed 14 Dec**: session attribution (last non-direct touch) across pages; the staff email gains Campaign medium, Campaign and Form page; covers all forms (22 had no source field) |
| 11 | L | §8.1 | Generic CTA copy dominates | "Speak to an advisor" ×53, "Talk to an Advisor" ×25 (inconsistent case); jurisdiction pages already use specific CTAs ("Start Your IFZA Setup") | Align on specific CTAs per page type | Content lead | Open |

## 3. Blocked on NIKKI (blueprint §15)

1. **Search Console + GA4 access**, or confirmation of who owns them. Needed for: indexing status, queries, landing pages, key-event verification, and whether GTM already tracks clicks.
2. **LinkedIn Page analytics** + founder-profile analytics.
3. **Enquiry inbox / lead history for 90–180 days**: source, service, market, qualified or not, response time, outcome.
4. **Confirmed service list, delivery scope, fee policy** (pricing pages publish figures; these need sign-off).
5. **Verified team bios and credentials** for author/reviewer lines (#8).
6. **Named enquiry owner + response-time standard** (§8.2).

## 4. After deploy: checks and GA4/GTM settings (needs access)

1. `curl -sI https://nikkiadvisory.com/index-old | grep -i x-robots` → `noindex, nofollow` (also `/index-xmas`, `/signature`).
2. Rich Results Test on `/dubai-mainland`, `/uae-mainland-pricing`, `/privacy-policy`: FAQ questions have no "+"/"−", and privacy has no FAQ.
3. GA4 Admin → Key events: mark `generate_lead` (and optionally `contact_click`) as key events.
4. GA4 Admin → Custom definitions: event-scoped dimensions `form_name`, `contact_method`, `link_area`, `cta_name`.
5. GA4 → Data stream → Enhanced measurement: turn **off** "Form interactions". It sends its own `form_start`, which would double ours.
6. GTM `GTM-MDLWDKW8`: if a GA4 event tag fires on custom event `generate_lead`, pause it. GA4 now receives `generate_lead` directly, so leaving it on double-counts visitors who accept both cookie types.
7. Submit one real test enquiry and check that the staff email shows Traffic source, Campaign medium, Campaign, Landing page and Form page.

## 5. Proposed Phase 2 order (code work that can start now)

Following the brief's rule to *fix whatever prevents contact or measurement first*:

1. ~~#1 contact-click + form-start events~~: done 14 Dec (plus #0 and #0b)
2. ~~#2 FAQ schema generator fix + re-run `update-seo.py`~~: done 14 Dec
3. ~~#5, #6 noindex the stray pages~~: done 14 Dec
4. ~~#10 UTM medium/campaign capture~~: done 14 Dec
5. #4, #7 once NIKKI decides
6. ~~Re-run `audit-seo.py` + `audit-site.py`; append the results to `health-log.md`~~: done 14 Dec

The keyword map, competitor matrix and content calendar in `SEO-Workbench.xlsx` were built before any Search Console
data was available. Revalidate them against real queries once access is granted (#1 under Blocked) before writing new content.
