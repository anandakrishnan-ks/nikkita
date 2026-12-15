# Nikki Advisory — SEO health log

## 2026-12-03 (baseline + implementation)
- Pages: 70 (50 root + 12 blog→20 + 404) · sitemap: 69 URLs
- audit-seo: PASS · 0 errors · 0 warnings · 349 FAQs matched to visible content
- audit-site: 0 broken links · 0 missing deps · 0 duplicate images
- Schema: Organization 69, FAQPage 57, BlogPosting 20, Service 31
- Changes since baseline: entity convergence, 7 pricing/jurisdiction FAQ pages, 8 new articles, dashboard tooling

## 2026-12-07 (weekly health)
- audit-seo: PASS · 0 errors · 0 warnings · 69 canonical pages · 7,765 internal links · 349 FAQs matched
- audit-site: 0 missing deps · 0 broken links · 0 duplicate images · 15,244 unreferenced (expected: worktrees/tools)
- update-seo.py: idempotent — no tracked files changed on this run
- Working-tree note: 2 pre-existing uncommitted deletions of brand media (`assets/images/brand/Nikki_Advisory_Meta_Ads_Budget_Overview_AED_INR.pdf`, `Nikki_Advisory_Trade_Name_Business_Activity_Clean.mp4`); absent on disk, tracked, referenced by no page (consistent with 0 broken links). Not introduced by this run and not committed here — awaiting owner decision.
- Fixes applied: none (all checks green)


## 2026-12-14 (blueprint Phase 2: measurement + schema fixes)
- Baseline against the Dec 2026 implementation blueprint: `tools/seo/blueprint-baseline-audit-2026-12-14.md`
- audit-seo: PASS · 0 errors · 0 warnings · 62 sitemap URLs · FAQPage 50 → 46 · 317 FAQs matched (4 fake FAQs removed)
- audit-site: 0 missing deps · 0 broken links · 0 duplicate images
- FAQ schema: `faq_entries()` only takes accordions inside FAQ blocks and drops aria-hidden icons; 14 pages regenerated; the audit now requires questions to end in "?"
- Measurement: all events go through `NikkiConsent.track()` (gtag event + GTM push); `generate_lead` had not been reaching GA4 for analytics-only visitors; new `contact_click`; `form_start` on every form; the mainland submit handler that double-counted was removed
- Attribution: session-level last non-direct touch (sessionStorage); the staff email gains Campaign medium, Campaign and Form page
- `.htaccess`: X-Robots-Tag noindex for index-old/copy/xmas/diwali and the signature pages
- Browser-tested locally with GA4, GTM and reCAPTCHA blocked: LinkedIn → article → contact → submit kept `linkedin/social/dec-test`; one `generate_lead` per accepted lead
- Pending: deploy; GA4/GTM settings and live checks in the baseline file §4
