# Nikki Advisory — SEO / AEO / GEO Implementation Report

Date: 3 December 2026 · Scope: local repository implementation + verification.
Production deployment of these changes still requires the normal Git → host
upload step (see `README.md`); nothing here has touched the live site.

## 1. Environment & tooling (Phase 1)

**Available and used**
- The `web/` folder is the full source of nikkiedvisory.com: a static HTML site
  (70 public pages after this work), not WordPress. PHP is only the enquiry-mail
  endpoint; Apache `.htaccess` handles clean URLs, canonicalisation and noindex rules.
- Repo-native tooling (extended, not replaced):
  - `tools/update-seo.py` — single source of truth: regenerates every page's
    title, meta, canonical, Open Graph/Twitter and JSON-LD, plus `sitemap.xml`,
    `feed.xml`, `llms.txt`. Idempotent.
  - `tools/audit-seo.py` / `tools/audit-site.py` — acceptance gates.
  - `tools/seo-config.json` — business identity + full page catalog.
  - `tools/regulatory-updates.json` + `tools/update-regulatory-updates.py` —
    verified regulatory update cards (official sources, effective dates).
- New tooling added under `tools/seo/`:
  - `SEO-Workbench.xlsx` — keyword database, backlink prospect tracker,
    competitor analysis, 90-day content calendar (4 sheets).
  - `drafts/article_*.py` — 8 publish-ready article content packages.
  - `publish-articles.py` — reusable article publishing pipeline
    (template clone → per-article head/schema/TOC/FAQ → config registration →
    listing cards → `update-seo.py`).
  - `generate-dashboard.py` → `dashboards/seo-dashboard.html` — local
    dashboard: live technical metrics + clearly-marked "not connected"
    performance layer.

**Not available (no access, not installed)**
- Google Search Console, GA4, GTM, Clarity, PageSpeed API, Bing WMT,
  Ahrefs/Semrush/SE Ranking, Moz, Majestic, WordPress (site is static HTML —
  no WordPress in scope), Google Docs/Sheets, Canva, social-publishing APIs.
- No such plugins/connectors exist in the app's plugin library, and the sandbox
  has no outbound access to nikkiedvisory.com or those services.
- Consequence: live ranking, index, CWV-field and backlink metrics are not
  measurable here. Nothing in the deliverables estimates them; the dashboard
  marks those cells as "awaiting GSC/GA4/Ahrefs".

**Access the owner can grant later (unblocks measurement & outreach)**
1. GSC + GA4 (via a connector or a periodic CSV export) — rankings, CTR, index.
2. A backlink tool (Ahrefs/Semrush) — referring domains, lost links, unlinked
   mention recovery.
3. Confirmation of Google Business Profile eligibility (real Ajman office) so
   the P0 local-SEO task can proceed without fake-listing risk.
4. Approval gate for any paid membership (chambers) or bulk directory work —
   none performed.

## 2. Baseline audit (Phase 2) — before changes

- 62 public pages (50 root + 12 blog + 404). Structural audit clean:
  0 broken internal links, 0 missing dependencies, 2 duplicate social images
  (harmless legacy pairs, left in place).
- Schema already rich: Organization/WebSite/Breadcrumb on all pages,
  Service on 31 pages, BlogPosting on 12, FAQPage on 42.
- **Defect found:** the Organization JSON-LD `image` field was inconsistent
  across 59 of 61 pages (three stale social-image generations), failing the
  repo's own "byte-identical entity" invariant → `audit-seo.py` status FAIL
  with 59 errors.
- **Content gap:** 22 public pages had no FAQ section, including all six
  pricing pages — the site's highest-value AEO/snippet targets.
- Homepage, meta, canonical, robots, sitemap, llms.txt, RSS all correct.

## 3. What was implemented

1. **Entity convergence** — re-ran `tools/update-seo.py` (the source of
   truth); all 62 pages now carry the identical Organization entity.
   `audit-seo.py`: 59 errors → 0. Committed `4212e3a`.
2. **AEO FAQ sections** added to the 6 pricing pages, RAKEZ and Dubai
   Silicon Oasis (34 new FAQs, all grounded in figures already published on
   the respective pages; schema auto-generated and matched to visible
   content). FAQPage schemas 42 → 49. Committed `93ead93`.
3. **8 new articles published to `blog/`** (each with Article schema,
   per-article TOC, FAQ block, internal links, disclaimer + official-source
   pointers, listing cards on all 4 blog index pages):
   - `uae-mainland-vs-free-zone` — comparison pillar + cost table
   - `uae-corporate-tax-guide` — 0%/9% rates, threshold, QFZP, small-business relief
   - `dubai-business-setup-cost` — itemised cost breakdown (AED figures from pricing pages)
   - `start-business-in-uae-step-by-step` — sequenced setup guide
   - `adgm-vs-difc` — financial-centre comparison
   - `uae-vat-registration-guide` — 5% VAT, thresholds, filing
   - `saudi-company-formation-guide` — MISA → CR → operational readiness (links existing KSA articles)
   - `bahrain-company-formation-guide` — cost (BHD 800+), sequence, approvals
   BlogPosting schemas 12 → 20; sitemap 61 → 69; category counts refreshed.
   Committed `33b0ed9`.
4. **Title-length fixes** — 2 over-long article titles shortened to ≤ 70 chars.
5. **Verification gates, all green:**
   - `tools/audit-seo.py`: PASS, 0 errors, 0 warnings (70 pages)
   - `tools/audit-site.py`: 0 broken links, 0 missing deps, 0 duplicate images
   - FAQ answers 349/349 matched to visible content
   - Homepage carousel auto-updated to the 7 newest dated articles.

## 4. What is deliberately NOT done (gates)

- **No external outreach sent** (directory/publishing lists are prepared in
  `SEO-Workbench.xlsx` with statuses "Not started").
- **No Google Business Profile, chamber memberships or paid listings** —
  need owner confirmation of eligible/real information first.
- **No live-metric dashboards** — no GSC/GA4/backlink credentials available.
- **No unverified regulatory claims** — all cost/fee figures trace to the
  site's own published pricing pages; tax/VAT statements are generic and
  disclaimed; official sources are linked in each article.
- **Not deployed** — commit to the repo; upload to the PHP host is the
  owner's next step, after which GSC "Request indexing" on the 8 new URLs
  and a sitemap resubmission is recommended.

## 5. Roadmap (continues per the workbench)

- Week 1: deploy → GSC indexing requests → start P1 backlink items
  (Ajman Chamber, DED/MISA resource-page citation requests, GMB).
- Weeks 1–8: execute the 90-day calendar remaining items (comparison + KSA
  refreshes); original "cost of doing business" report as the link magnet.
- Ongoing: weekly `audit-site.py` + `audit-seo.py`; monthly GSC/keyword
  review once access exists.
