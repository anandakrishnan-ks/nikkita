# NIKKI Advisory — White-hat backlink programme

Prepared 22 December 2026 for nikkiadvisory.com. Nothing in this folder has been published, submitted or sent. Every external action below waits for your approval, and you handle every password and verification code.

## What is in this folder

| File | What it is |
|---|---|
| `README.md` (this file) | Article audit, site fixes, prioritised platforms, rollout plan, what needs your action |
| [`backlink-tracker.xlsx`](backlink-tracker.xlsx) | The live tracker: one row per link opportunity, plus the audit and platform sheets. Update the Status and Date columns as you go |
| [`backlink-tracker.csv`](backlink-tracker.csv) | Snapshot of the Tracker sheet, for Google Sheets import or diffing |
| [`drafts/`](drafts/) | One file per article: LinkedIn post, LinkedIn article, Medium settings and Quora answers |
| [`medium/`](medium/) | Full Medium-ready text of each article, generated from the live page, with the canonical link set out at the top |
| [`paste/index.html`](paste/index.html) | Open in a browser: copy buttons for every draft, with formatting kept for Medium and LinkedIn |
| [`business-profile-kit.md`](business-profile-kit.md) | Name, contact details, descriptions and categories to use identically on every listing |
| [`outreach-templates.md`](outreach-templates.md) | Email templates for expert commentary, free zone partner programmes and unlinked mentions |
| `build_kits.py` | Regenerates `medium/` and `paste/` from `blog/` and `drafts/` after a new article ships |
| `build_tracker.py` | Builds the tracker workbook. It refuses to overwrite an existing tracker unless run with `--force` |

To rebuild after editing a draft or publishing a new article (add a new `drafts/NN-slug.md` in the same format first):

```bash
python3 tools/backlinks/build_kits.py
```

The tracker builder needs `openpyxl` (`python3 -m pip install openpyxl`). Once you start editing the workbook, add new rows by hand rather than rebuilding it.

**Relation to the SEO workbench:** `tools/seo/SEO-Workbench.xlsx` has a "Backlink Prospects" sheet from the December SEO work. Its relevant items (Google Business Profile, LinkedIn, Medium, chambers, business media, unlinked mentions) are carried into this tracker, which is now the place to log progress. Two of its ideas are deliberately not carried over: asking government portals (DED, MISA) to cite the site, since they rarely link to private advisers, and a "Startup GCC-type" directory list, which falls under the mass-directory caution below.

## 1. Article audit

All 14 articles are live, indexable (`index, follow`), self-canonical, listed in `sitemap.xml` and `feed.xml`, and linked from `blogs.html` and their country hub. Word counts are approximate body text.

| # | Article | URL | Country | Topic | Main keyword | Published | Words |
|---|---|---|---|---|---|---|---|
| 01 | Can You Open a UAE Corporate Bank Account Without a UAE Residence Visa? | [/blog/uae-corporate-bank-account-without-residence-visa](https://nikkiadvisory.com/blog/uae-corporate-bank-account-without-residence-visa) | UAE | Corporate banking for non-resident shareholders: KYC, signatories, client contracts, visa vs no-visa setup | UAE corporate bank account without residence visa | 15 Dec 2026 | 1,900 |
| 02 | UAE Financial Free Zones Law 2026: What's Changing? | [/blog/uae-financial-free-zones-law-2026](https://nikkiadvisory.com/blog/uae-financial-free-zones-law-2026) | UAE | 29 Nov 2026 announcement: ADGM/DIFC mainland access, AED for FinTech, treasury centres | UAE Financial Free Zones Law 2026 | 7 Dec 2026 | 2,000 |
| 03 | Product Registration in the UAE: Requirements, Authorities, HS Codes & Market Entry | [/blog/uae-product-registration](https://nikkiadvisory.com/blog/uae-product-registration) | UAE | Montaji+, MoIAT, EDE, HS codes, documents, mainland vs free zone importer | UAE product registration | 26 Nov 2026 | 2,800 |
| 04 | Can a UAE Free Zone Company Move to Mainland? (2026 Guide) | [/blog/uae-free-zone-mainland-company-transfer-options](https://nikkiadvisory.com/blog/uae-free-zone-mainland-company-transfer-options) | UAE | Article 15 bis registration transfer, branches, Dubai permit, Abu Dhabi Dual Licence, tax | move free zone company to mainland UAE | 23 Nov 2026 | 2,300 |
| 05 | Saudi MISA Licence Guide 2026 | [/blog/saudi-misa-licence-guide-2026](https://nikkiadvisory.com/blog/saudi-misa-licence-guide-2026) | Saudi Arabia | MISA eligibility, routes, post-approval deadlines, what follows MISA | MISA licence | 28 Oct 2026 | 2,400 |
| 06 | UAE Golden Residency 2026: Which Route Actually Applies to You? | [/blog/uae-golden-residency-2026](https://nikkiadvisory.com/blog/uae-golden-residency-2026) | UAE | Property, investment, entrepreneur, professional, talent and graduate routes | UAE Golden Visa eligibility 2026 | 25 Sep 2026 | 2,200 |
| 07 | Starting a Transport Business in Saudi Arabia: Which TGA License Do You Actually Need? | [/blog/saudi-transport-tga-license](https://nikkiadvisory.com/blog/saudi-transport-tga-license) | Saudi Arabia | TGA land-transport activities, fleet minimums, setup sequence, investor routes | TGA licence Saudi Arabia | 17 Sep 2026 | 1,900 |
| 08 | SAMA Licensing for Fintech: Which Pathway Applies to Your Business | [/blog/sama-licensing-fintech](https://nikkiadvisory.com/blog/sama-licensing-fintech) | Saudi Arabia | SAMA vs CMA, PI/EMI, open banking, BNPL, sandbox, setup journey | SAMA fintech licence | 3 Sep 2026 | 3,700 |
| 09 | Bahrain for Fintech: Whether It Is the Right GCC Base | [/blog/bahrain-fintech-gcc-base](https://nikkiadvisory.com/blog/bahrain-fintech-gcc-base) | Bahrain | CBB framework, sandbox, three founder profiles, GCC sequencing, costs | Bahrain fintech licence (CBB) | 24 Aug 2026 | 3,700 |
| 10 | Saudi Trading: The Questions Every Foreign Investor Should Ask | [/blog/saudi-trading-foreign-investor](https://nikkiadvisory.com/blog/saudi-trading-foreign-investor) | Saudi Arabia | Trading vs services vs distributor, ownership, tax, SABER/SFDA, Saudization | Saudi trading licence for foreign investors | 16 Aug 2026 | 4,400 |
| 11 | Entering Saudi Arabia: 10 Strategic Decisions Before Company Formation | [/blog/saudi-entry-strategic-decisions](https://nikkiadvisory.com/blog/saudi-entry-strategic-decisions) | Saudi Arabia | Objectives, activities, structure, regulation, workforce, readiness, GCC planning | company formation in Saudi Arabia | 5 Aug 2026 | 2,000 |
| 12 | Saudi AI Is Scaling. Is Your Market Entry Ready? | [/blog/saudi-ai-market-entry](https://nikkiadvisory.com/blog/saudi-ai-market-entry) | Saudi Arabia | Five structuring questions for AI, SaaS and data businesses, including PDPL | Saudi AI market entry | 4 Jul 2026 | 800 |
| 13 | Some Companies Just Dropped a Nitaqat Tier — Without Changing Their Workforce | [/blog/saudi-nitaqat-2026](https://nikkiadvisory.com/blog/saudi-nitaqat-2026) | Saudi Arabia | April 2026 Nitaqat cycle, c-values, Yellow tier removed, Qiwa documentation | Nitaqat 2026 | 27 Jun 2026 | 400 |
| 14 | Getting the MISA License Is the Easy Part | [/blog/misa-license-operational-readiness](https://nikkiadvisory.com/blog/misa-license-operational-readiness) | Saudi Arabia | Post-licence readiness: Saudization, banking and payroll, activity scope, RHQ | after MISA registration (Saudi operational readiness) | 30 May 2026 | 800 |

Coverage: UAE 5, Saudi Arabia 8, Bahrain 1. Hub pages: [/blogs](https://nikkiadvisory.com/blogs), [/blogs-uae](https://nikkiadvisory.com/blogs-uae), [/blogs-saudi-arabia](https://nikkiadvisory.com/blogs-saudi-arabia), [/blogs-bahrain](https://nikkiadvisory.com/blogs-bahrain).

### Site fixes

**Fixed on 22 December 2026** (in the working tree, not yet committed or deployed):

1. **`llms.txt` now lists all 14 articles**, newest first. The four Saudi articles that were missing were added to `llms_sections` in `tools/seo-config.json`, then the file was regenerated.
2. **Golden Residency article:** the stray "Property decision. Bahrain:" label now reads "Property Investor", matching the other items, and "Recognized specifically requires…" now reads "Route 2 specifically requires…".
3. **MISA guide title:** the trailing colon is gone from the H1, the feed, the structured-data headline, both blog hubs and the homepage cards. The subtitle beneath the H1 is unchanged.
4. **Internal links:** articles 06–14 gained 28 contextual links to the country pages (`/saudi-arabia`, `/bahrain`, `/bahrain-pricing`, `/business-setup-uae`), the compliance and PRO service pages, and companion guides (the MISA guide, Nitaqat, SAMA and Bahrain fintech). The link style moved from `uae-free-zone-mainland-transfer.css` to the shared `blog-detail.css`, so every article now renders it. The Medium copies carry these links automatically.

**Still open:**

5. **Unsourced market statistics** in older Saudi articles: FDI figures and the "184 regional headquarters" count (article 14), the LEAP 2025 AI figure (12), "USD 9.1 billion through 70 deals" (11) and "301 fintech companies" (08). They carry no citation. The Medium copies leave them out, and the drafts never use them. Either cite an official source on the site or remove them.
6. **Theme CSS bundles are behind the HTML.** The CSS build had been failing since 3 December because the email-signature pages weren't on its list of private pages; that's now fixed in `tools/build-performance.mjs`. A full rebuild, though, would also add six selectors to the shared theme bundles (`.carousel`, `hr`, `.accordion`, `.flex-wrap`, `.card>hr`, `b`), which could visibly change the homepage carousel and the `<hr>` in article 04. Those theme files were kept at their committed versions; do the full rebuild as its own change, with a visual check.
7. **No analytics or Search Console connection.** The site has no GA4 tag, and `tools/seo/SEO-implementation-report.md` notes that Search Console and Bing Webmaster Tools are not connected. Without them you cannot see which backlinks Google has found. Setting them up is the first step in the plan below.

## 2. Platforms, in priority order

What each kind of link does: most social and publishing platforms (LinkedIn, Medium, Quora, Substack) mark outbound links `nofollow` or `ugc`. Their value is referral traffic, brand discovery, entity consistency for Google and AI assistants, and the chance that a journalist or partner finds the article and links to it editorially. Profiles and listings (Google Business Profile, Bing, Crunchbase, chambers, free zone partner pages) build the entity signals that local and brand searches rely on. Editorial links from relevant publications and authorities carry the most weight, and they are earned, never bought.

### P0 — foundations (week 1)

| Platform | Why it matters for a GCC business-setup consultancy | What it needs from you |
|---|---|---|
| **Google Search Console + Bing Webmaster Tools** | Not a link source but the measurement layer: the Links report shows which backlinks Google has found. Bing's index also feeds Copilot and ChatGPT search. | Sign in; verify the domain (a DNS TXT record, or a file upload to the site) |
| **Google Business Profile** | The strongest local signal for "business setup consultant Ajman / UAE" searches and Maps. Posts can link to each new article. | Eligible only if the Ajman office is a real place where clients are met during stated hours, or as a service-area business with the address hidden. A virtual office does not qualify. You sign in and complete Google's verification (often video) |
| **LinkedIn company page** (exists) | Your main B2B channel and an entity source already listed in the site's `sameAs`. Complete the About section, website, specialties and locations, then post every article. | Page admin access |
| **LinkedIn founder profile** (Nikita D) | Founder posts usually reach further than page posts. Long-form LinkedIn articles live here or on the page. | Founder's sign-in, or a delegate posting the founder's approved drafts |
| **Bing Places for Business** | Bing Maps and Bing local results. Since October 2025 it can import a verified Google profile, carrying the verification over. | Do this after Google Business Profile is verified; you sign in with Google and grant permission |

### P1 — authority and syndication (weeks 1–6)

| Platform | Why | What it needs from you |
|---|---|---|
| **Medium** | Republish full articles with a canonical link back to the original, so Google credits nikkiadvisory.com. The Import tool sets the canonical link automatically and backdates the story. Every copy keeps the article's internal links to your service pages. | A Medium account (brand or founder), with a bio and a website link |
| **Quora** | Founders and HR teams ask exactly the questions these articles answer (Golden Visa routes, 100% Saudi ownership, banking without residency). Good answers rank in Google and are cited by AI assistants. | A personal profile, ideally the founder's, with the credential "Founder, NIKKI Advisory". Answers must disclose that affiliation |
| **Crunchbase** | A free company profile that knowledge panels, AI tools and investors read. It links to the website and LinkedIn. | Account creation; Crunchbase may ask you to verify with an @nikkiadvisory.com email |
| **Apple Business Connect** | Apple Maps listing for iPhone users across the GCC. Same eligibility logic as Google. | Apple ID sign-in and verification |
| **Ajman Chamber of Commerce** | The local chamber for your headquarters. Member directories are trusted citations. | Check whether your licence already includes membership and whether the directory shows a website |
| **Free zone partner programmes** (IFZA, Meydan, SPC, RAKEZ, Shams, Ajman Free Zone) | The most relevant links available to a setup consultancy: the zones' own partner or agent listings. The site already has a page for each zone. Each runs its own scheme, with its own eligibility and terms. | A commercial decision: partner agreements may involve obligations or fees. Enquiry template in `outreach-templates.md` |
| **Expert commentary to business media** (Gulf Business, Khaleej Times, Gulf News, The National, Arabian Business, Entrepreneur Middle East) | Editorial links are the high-value end of white-hat. The Financial Free Zones Law and the free zone to mainland transfer are timely, explainable angles. | You approve and send each pitch (template provided). Decline any request to pay for a link, or make sure the publication marks it as sponsored |

### P2 — supporting

| Platform | Why | Note |
|---|---|---|
| **Substack** | A monthly "GCC regulatory brief" newsletter that summarises new articles and links to them | Substack has no canonical-link setting, so publish summaries rather than full copies |
| **Journalist request platforms** (for example Qwoted, Featured) | Answer reporters' requests on GCC setup, residency and banking | Check each platform's current terms; only answer where you have genuine expertise |
| **Clutch** | B2B service directory with verified client reviews | Worth it only once a few clients will leave verified reviews |
| **Yellow Pages UAE, 2GIS** | Consistent name, address and phone citations | Free tiers only; identical details from the profile kit |
| **Dubai Chamber, Bahrain Chamber, Saudi Business Council** | Carried over from the SEO workbench | Only if you are eligible (local registration) and approve any membership fee |

### Deliberately skipped (Google spam policies)

[Google's spam policies](https://developers.google.com/search/docs/essentials/spam-policies) treat links made to manipulate rankings as link spam. A penalty would cost far more than any link is worth, so the programme skips:

- Buying or selling links, "DA 90 backlink" packages and paid guest posts without `rel="sponsored"`
- Private blog networks (PBNs), expired-domain redirects, and link exchanges ("I'll link to you if you link to me")
- Mass directory or bookmarking submissions and low-quality "write for us" guest-post farms
- Blog-comment, forum and Q&A spam, including pasting links into unrelated Quora answers
- Spun or AI-rewritten copies of articles spread across sites (scaled content abuse)
- Press releases stuffed with keyword anchors
- Writing your own Wikipedia article: conflict-of-interest rules apply, and notability is unlikely yet

## 3. How each channel is used

- **Medium = full copy with a canonical link.** Use Medium's Import tool with the clean article URL; it sets the canonical link and the original date. If the import fails or mangles tables, paste the text from `paste/` into a new story and set Story settings → Advanced settings → Customize canonical link. Only the story's author can set it.
- **LinkedIn = adapted, not duplicated.** LinkedIn has no canonical setting, and its domain is strong enough to outrank you with a copy of your own article. Every LinkedIn article draft is therefore a shorter adaptation, around 500–650 words, with its own angle, linking to the full guide.
- **Quora = answer first, link second.** Every answer stands on its own, discloses the affiliation and includes at most one link, where it adds depth. Answer questions that already exist; search for each suggested question wording rather than posting it yourself.
- **Anchor text:** a natural mix of the brand ("NIKKI Advisory"), descriptive titles ("our guide to UAE product registration") and bare URLs. Avoid repeating exact-match commercial phrases such as "best business setup UAE".
- **Cadence:** two or three articles a week across channels, not all 14 in one day. Space the channels for one article over a few days: LinkedIn post, then LinkedIn article or Medium, then Quora.
- **Time-sensitive articles:** before posting 02 (Financial Free Zones Law), 13 (Nitaqat) or 05 (MISA), check whether anything has changed since publication. Each draft lists its own pre-publish checks.
- **UTM tags:** optional, and only useful once GA4 is installed. Never put UTMs in a canonical URL or a profile's website field.

## 4. Rollout plan

| Week | Foundations | Syndication (LinkedIn post → LinkedIn article / Medium → Quora) |
|---|---|---|
| 1 (week of 4 Jan 2027) | Search Console and Bing Webmaster Tools; complete the LinkedIn page; create Medium, Quora and Crunchbase profiles; start Google Business Profile verification | 02 Financial Free Zones Law (timely), 01 bank account |
| 2 | Bing Places import once Google is verified; Apple Business Connect; send the Financial Free Zones Law commentary pitch | 04 free zone to mainland, 06 Golden Residency |
| 3 | Free zone partner enquiries; Ajman Chamber listing check | 05 MISA guide, 03 product registration |
| 4 | Journalist-request platform profiles | 10 Saudi trading, 08 SAMA fintech |
| 5 | First month-end review in Search Console's Links report | 09 Bahrain fintech, 07 TGA transport |
| 6 | Substack brief (optional), compiling the month's articles | 11 Saudi entry decisions, 13 Nitaqat |
| 7 | Review: which channels sent traffic or links | 12 Saudi AI, 14 MISA readiness |

New articles join the same cycle: publish on the site, wait at least 48 hours so Google indexes the original first, then syndicate.

## 5. What needs your action

Nothing has been created, accepted, submitted or posted. Each item needs your yes, and every password and verification code stays with you.

| Action | Platform | Type |
|---|---|---|
| Verify the domain | Google Search Console, Bing Webmaster Tools | Sign-in + DNS or file verification |
| Confirm the Ajman office is eligible, then create and verify the profile | Google Business Profile | Eligibility decision + sign-in + Google's verification |
| Import the verified profile | Bing Places | Sign-in + grant Google permission |
| Create and verify the listing | Apple Business Connect | Sign-in + verification |
| Update About, website, specialties and locations | LinkedIn company page | Admin sign-in; approve the copy in the profile kit |
| Decide who publishes (company page or founder) | LinkedIn | Decision |
| Create the profile and accept terms | Medium, Quora, Crunchbase, optional Substack | Account creation + terms |
| Approve each post before it goes live | All drafts | Per-post approval |
| Decide on partner programmes (possible fees or obligations) | IFZA, Meydan, SPC, RAKEZ, Shams, Ajman Free Zone | Commercial decision + sending the enquiry |
| Approve and send pitches | Business media, journalist platforms | Per-email approval |
| Commit and deploy the 22 December site fixes (section 1) before syndicating | nikkiadvisory.com | Review, commit, upload |
| Supply the full street address, founding year and team size | Profile kit placeholders | Information |

If you are signed in to these platforms in Chrome, posts can be prepared there for you to review. Each one is published only after you confirm that specific post.

## Sources consulted

- [Google Search spam policies](https://developers.google.com/search/docs/essentials/spam-policies)
- [Medium Help: Set a canonical link](https://help.medium.com/hc/en-us/articles/360033930293-Set-a-canonical-link) and [Importing a post to Medium](https://help.medium.com/hc/en-us/articles/214550207-Import-post)
- [Bing blog: the new Bing Places for Business (October 2025)](https://blogs.bing.com/search/October-2025/Introducing-the-New-Bing-Places-for-Business-Built-for-Business-Owners,-Powered-by-Research)
- Substack's lack of a canonical setting: writer reports such as [this one](https://anshulkumar.substack.com/p/can-you-post-the-same-blog-on-substack); confirm in Substack's settings before relying on it
- Free zone partner schemes: [IFZA's partner model (Gulf News, 2023)](https://gulfnews.com/business/ifza-strengthens-its-presence-through-partnerships-1.1664196495602); terms to be confirmed with each zone
