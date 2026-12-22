#!/usr/bin/env python3
"""Build the backlink tracker workbook (and a CSV snapshot of its Tracker sheet).

The workbook is meant to be edited by hand once created, so this script refuses to
overwrite an existing tracker unless run with --force.

Requires openpyxl:  python3 -m pip install openpyxl
Run from the repository root:  python3 tools/backlinks/build_tracker.py [--force]
"""
from __future__ import annotations

import csv
import datetime as dt
import sys
from pathlib import Path

from openpyxl import Workbook
from openpyxl.formatting.rule import FormulaRule
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from build_kits import DRAFTS, parse_draft  # noqa: E402

XLSX = HERE / "backlink-tracker.xlsx"
CSV_OUT = HERE / "backlink-tracker.csv"
SITE = "https://nikkiadvisory.com"
TODAY = dt.date(2026, 12, 22)

STATUSES = ["Not started", "Research", "Draft ready", "Awaiting approval", "Awaiting your sign-in",
            "Submitted", "Live", "Needs update", "Rejected", "Skipped"]
STATUS_FILL = {"Live": "D9EAD3", "Submitted": "FFF2CC", "Draft ready": "DDEBF7", "Awaiting approval": "FCE4D6",
               "Awaiting your sign-in": "FCE4D6", "Needs update": "FCE4D6", "Research": "EDEDED",
               "Rejected": "F4CCCC", "Skipped": "EDEDED"}

# Syndication week per article number (README section 4).
WEEK = {"02": 1, "01": 1, "04": 2, "06": 2, "05": 3, "03": 3, "10": 4, "08": 4, "09": 5, "07": 5,
        "11": 6, "13": 6, "12": 7, "14": 7}

LINKEDIN_PAGE = "https://www.linkedin.com/company/nikkiadvisory/"

HEADERS = ["ID", "Priority", "Platform", "Profile URL", "Target page", "Anchor text", "Status", "Date", "Notes",
           "Type", "Live post URL", "Draft / asset", "Your action needed", "Expected link", "Week"]

# Foundations, listings and outreach: (priority, platform, profile URL, target, anchor, status, notes,
#                                      type, asset, action, link, week)
FOUNDATIONS = [
    ("P0", "Google Search Console", "https://search.google.com/search-console", f"{SITE}/",
     "n/a", "Awaiting your sign-in",
     "Measurement layer: the Links report shows which backlinks Google has found. Submit sitemap.xml once verified.",
     "Measurement", "", "Sign in; verify domain (DNS TXT or file upload)", "n/a", 1),
    ("P0", "Bing Webmaster Tools", "https://www.bing.com/webmasters", f"{SITE}/", "n/a", "Awaiting your sign-in",
     "Can import the verified Search Console property. Bing's index also feeds Copilot and ChatGPT search.",
     "Measurement", "", "Sign in; import from Search Console or verify", "n/a", 1),
    ("P0", "Google Business Profile", "https://business.google.com/", f"{SITE}/",
     "Website field: https://nikkiadvisory.com/", "Awaiting your sign-in",
     "Eligible only if the Ajman office is staffed and clients are met there, or as a service-area business "
     "with the address hidden. Never a virtual office. Use the profile kit text. Once live, share each article as an update.",
     "Listing", "business-profile-kit.md", "Confirm eligibility; sign in; complete Google's verification", "Website link", 1),
    ("P0", "LinkedIn company page", LINKEDIN_PAGE, f"{SITE}/", "Website field + About section",
     "Needs update", "Exists. Update About, website, specialties and locations from the profile kit.",
     "Profile", "business-profile-kit.md", "Admin sign-in; approve copy", "nofollow", 1),
    ("P0", "LinkedIn founder profile (Nikita D)", "", f"{SITE}/blogs",
     "Website in contact info; Featured: blogs hub", "Not started",
     "Founder posts usually reach further than page posts. Decide who publishes the LinkedIn articles.",
     "Profile", "business-profile-kit.md", "Founder sign-in or approval to post on their behalf", "nofollow", 1),
    ("P0", "Bing Places for Business", "https://www.bing.com/forbusiness", f"{SITE}/",
     "Website field: https://nikkiadvisory.com/", "Not started",
     "Do after Google Business Profile is verified: the import carries the verification over.",
     "Listing", "business-profile-kit.md", "Sign in; grant Google permission for the import", "Website link", 2),
    ("P1", "Medium (profile)", "https://medium.com/", f"{SITE}/", "Bio: NIKKI Advisory + website",
     "Not started", "Brand or founder account. Needed before the Medium rows below.",
     "Profile", "business-profile-kit.md", "Create account; accept terms", "nofollow", 1),
    ("P1", "Quora (profile)", "https://www.quora.com/", f"{SITE}/", "Credential: Founder, NIKKI Advisory; website in bio",
     "Not started", "Personal profile (founder ideal). Answers must disclose the affiliation.",
     "Profile", "business-profile-kit.md", "Create account; accept terms", "nofollow", 1),
    ("P1", "Crunchbase", "https://www.crunchbase.com/", f"{SITE}/", "Website + LinkedIn fields", "Not started",
     "Free company profile read by knowledge panels, AI tools and investors. May ask for an @nikkiadvisory.com email.",
     "Listing", "business-profile-kit.md", "Create account; verify affiliation; supply founding year and team size",
     "Website link", 1),
    ("P1", "Apple Business Connect", "https://businessconnect.apple.com/", f"{SITE}/", "Website field",
     "Not started", "Apple Maps listing. Same eligibility logic as Google Business Profile.",
     "Listing", "business-profile-kit.md", "Apple ID sign-in; verification", "Website link", 2),
    ("P1", "Ajman Chamber of Commerce", "https://www.ajmanchamber.ae/", f"{SITE}/", "NIKKI Advisory (member listing)",
     "Research", "HQ chamber. Check whether your licence includes membership and whether the directory shows a website.",
     "Citation", "", "Check membership status; approve any fee", "Unknown", 3),
    ("P1", "IFZA partner programme", "https://ifza.com/", f"{SITE}/ifza", "NIKKI Advisory", "Research",
     "Ask about authorised partner listing. Commercial decision: terms or obligations may apply.",
     "Partner listing", "outreach-templates.md", "Decide; send enquiry", "Unknown", 3),
    ("P1", "Meydan Free Zone partner programme", "https://www.meydanfz.ae/",
     f"{SITE}/meydan-free-zone-company-formation", "NIKKI Advisory", "Research",
     "Ask about partner listing. Commercial decision.", "Partner listing", "outreach-templates.md",
     "Decide; send enquiry", "Unknown", 3),
    ("P1", "SPC Free Zone partner programme", "https://www.spcfz.ae/", f"{SITE}/spc-free-zone-company-formation",
     "NIKKI Advisory", "Research", "Ask about partner listing. Commercial decision.", "Partner listing",
     "outreach-templates.md", "Decide; send enquiry", "Unknown", 3),
    ("P1", "RAKEZ partner programme", "https://rakez.com/", f"{SITE}/rakez", "NIKKI Advisory", "Research",
     "Ask about partner listing. Commercial decision.", "Partner listing", "outreach-templates.md",
     "Decide; send enquiry", "Unknown", 3),
    ("P1", "Shams partner programme", "https://www.shams.ae/", f"{SITE}/shams", "NIKKI Advisory", "Research",
     "Ask about agent or partner listing. Commercial decision.", "Partner listing", "outreach-templates.md",
     "Decide; send enquiry", "Unknown", 3),
    ("P1", "Ajman Free Zone partner programme", "https://www.afz.ae/",
     f"{SITE}/ajman-free-zone-company-formation", "NIKKI Advisory", "Research",
     "Local to the HQ emirate. Ask about agent or partner listing. Commercial decision.", "Partner listing",
     "outreach-templates.md", "Decide; send enquiry", "Unknown", 3),
    ("P1", "Business media: Financial Free Zones Law commentary", "", f"{SITE}/blog/uae-financial-free-zones-law-2026",
     "Editorial (publication's choice)", "Draft ready",
     "Pitch to Gulf Business, Khaleej Times, Gulf News, The National, Arabian Business. Check for new legal text first. "
     "Never pay for placement.", "Outreach", "outreach-templates.md#1", "Approve and send each pitch", "Editorial", 2),
    ("P1", "Business media: free zone to mainland commentary", "",
     f"{SITE}/blog/uae-free-zone-mainland-company-transfer-options", "Editorial (publication's choice)",
     "Draft ready", "Second commentary angle; pitch after the first, to different desks.",
     "Outreach", "outreach-templates.md#1", "Approve and send each pitch", "Editorial", 4),
    ("P2", "Journalist request platforms (e.g. Qwoted, Featured)", "", f"{SITE}/blogs", "Expert quote + site link",
     "Not started", "Answer only genuine GCC setup, residency and banking requests. Check current terms.",
     "Outreach", "", "Create account; approve each response", "Editorial", 4),
    ("P2", "Substack (monthly GCC regulatory brief)", "https://substack.com/", f"{SITE}/blogs",
     "Descriptive article titles", "Not started",
     "No canonical-link setting: publish summaries that link to the articles, not full copies.",
     "Newsletter", "", "Create account; approve each issue", "nofollow", 6),
    ("P2", "Clutch", "https://clutch.co/", f"{SITE}/", "Website field", "Not started",
     "Only worth it once clients will leave verified reviews.", "Listing", "business-profile-kit.md",
     "Create account; invite clients to review", "Unknown", 6),
    ("P2", "Yellow Pages UAE", "https://www.yellowpages-uae.com/", f"{SITE}/", "Website field", "Research",
     "Free tier only, identical name, address and phone. Skip if only paid listings include a website link.",
     "Citation", "business-profile-kit.md", "Create listing; accept terms", "Unknown", 5),
    ("P2", "2GIS (UAE)", "https://2gis.ae/", f"{SITE}/", "Website field", "Research",
     "Map and directory app used in the UAE. Free listing; identical details.", "Citation",
     "business-profile-kit.md", "Create listing; accept terms", "Unknown", 5),
    ("P2", "Instagram and Facebook bios", "https://www.instagram.com/nikkiadvisory/", f"{SITE}/",
     "Bio link: https://nikkiadvisory.com/", "Needs update",
     "Existing profiles. Make sure the bio link and business details match the profile kit.", "Profile",
     "business-profile-kit.md", "Sign in; update bio", "nofollow", 2),
    ("P2", "Unlinked brand mentions", "", f"{SITE}/", "NIKKI Advisory", "Not started",
     "Set a Google Alert for \"NIKKI Advisory\"; ask sites that mention the firm without a link to add one.",
     "Outreach", "outreach-templates.md#3", "Approve each request", "Editorial", 5),
    ("P3", "Dubai Chamber / UAE chambers", "", f"{SITE}/", "NIKKI Advisory",
     "Research", "Carried over from SEO-Workbench. Only if eligible; membership may carry a fee.", "Citation", "",
     "Decide on eligibility and fee", "Unknown", 7),
    ("P3", "Bahrain and Saudi chambers", "", f"{SITE}/", "NIKKI Advisory", "Skipped",
     "Requires a local commercial registration in Bahrain or Saudi Arabia. Revisit if one is opened; never list an address you do not hold.",
     "Citation", "", "None for now", "Unknown", ""),
]


def article_rows(drafts: list[dict]) -> list[list]:
    rows = []
    for d in sorted(drafts, key=lambda x: (WEEK.get(x["num"], 9), x["num"])):
        n, url, title = d["num"], d["meta"]["Original URL"], d["title"]
        week = WEEK.get(n, "")
        draft = f"drafts/{n}-{d['slug']}.md"
        checks = d["meta"].get("Pre-publish checks", "")
        check_note = "Pre-publish checks in the draft. " if checks and not checks.lower().startswith("none") else ""
        rows.append([f"A{n}-LI", "P1", "LinkedIn post (company page)", LINKEDIN_PAGE, url, "Bare URL (link preview)",
                     "Draft ready", TODAY, check_note + "Awaiting your approval.", "Syndication", "",
                     draft + " · LinkedIn post", "Approve post", "nofollow", week])
        art_kind = "LinkedIn carousel (document post)" if "carousel" in d["article_name"].lower() else "LinkedIn article"
        rows.append([f"A{n}-LA", "P1", f"{art_kind} (founder or page)", "", url,
                     f"Read the full guide: {title}" if "article" in art_kind else "nikkiadvisory.com/blog link on last slide",
                     "Draft ready", TODAY,
                     "Adapted version (LinkedIn has no canonical tag). Post 2–3 days after the LinkedIn post." if "article" in art_kind
                     else "Original is short, so a carousel replaces the article. Design slides in brand style.",
                     "Syndication", "", draft + " · " + d["article_name"], "Approve; choose founder or page", "nofollow", week])
        rows.append([f"A{n}-MD", "P1", "Medium", "", url, "Canonical link + \"Originally published on NIKKI Advisory\"",
                     "Draft ready", TODAY,
                     "Import at medium.com/p/import (sets canonical automatically). Fallback: paste kit + set canonical manually.",
                     "Syndication", "", f"medium/{n}-{d['slug']}.md", "Create Medium profile; approve", "nofollow + canonical",
                     week])
        for i, (q, _) in enumerate(d["quora"], 1):
            rows.append([f"A{n}-Q{i}", "P1", "Quora answer", "", url, "Bare URL (one link, affiliation disclosed)",
                         "Draft ready", TODAY, f"Find this or a close existing question: \"{q}\"", "Answer", "",
                         draft + f" · Quora Q{i}", "Create Quora profile; approve answer", "nofollow (ugc)", week])
    return rows


def foundation_rows() -> list[list]:
    rows = []
    for i, f in enumerate(FOUNDATIONS, 1):
        pri, platform, profile, target, anchor, status, notes, typ, asset, action, link, week = f
        date = TODAY if status == "Draft ready" else None
        rows.append([f"F{i:02d}", pri, platform, profile, target, anchor, status, date, notes, typ, "", asset,
                     action, link, week])
    return rows


def style_header(ws, widths):
    head_fill = PatternFill("solid", fgColor="1F1D1A")
    for c, w in enumerate(widths, 1):
        cell = ws.cell(row=1, column=c)
        cell.font = Font(bold=True, color="FBF8F1")
        cell.fill = head_fill
        cell.alignment = Alignment(vertical="center", wrap_text=True)
        ws.column_dimensions[get_column_letter(c)].width = w
    ws.freeze_panes = "A2"
    ws.row_dimensions[1].height = 30


def write_sheet(ws, headers, rows, widths, wrap_cols=()):
    ws.append(headers)
    for r in rows:
        ws.append(r)
    style_header(ws, widths)
    for row in ws.iter_rows(min_row=2):
        for cell in row:
            cell.alignment = Alignment(vertical="top", wrap_text=cell.column in wrap_cols)
    ws.auto_filter.ref = ws.dimensions


def build(drafts: list[dict]) -> list[list]:
    wb = Workbook()
    ws = wb.active
    ws.title = "Tracker"
    rows = foundation_rows() + article_rows(drafts)
    write_sheet(ws, HEADERS, rows, [9, 8, 34, 30, 44, 34, 18, 12, 60, 14, 30, 40, 34, 16, 7], wrap_cols={3, 6, 9, 13})
    for r in range(2, ws.max_row + 1):
        ws.cell(row=r, column=8).number_format = "dd mmm yyyy"
        for col in (4, 5, 11):
            c = ws.cell(row=r, column=col)
            if isinstance(c.value, str) and c.value.startswith("http"):
                c.hyperlink = c.value
                c.font = Font(color="1F4E79", underline="single")
    dv = DataValidation(type="list", formula1='"' + ",".join(STATUSES) + '"', allow_blank=True,
                        showErrorMessage=True, errorTitle="Status", error="Pick a status from the list (see Read me).")
    ws.add_data_validation(dv)
    dv.add(f"G2:G{ws.max_row + 200}")
    for status, colour in STATUS_FILL.items():
        ws.conditional_formatting.add(f"A2:O{ws.max_row + 200}", FormulaRule(
            formula=[f'$G2="{status}"'], fill=PatternFill("solid", fgColor=colour)))

    # Article audit
    audit = wb.create_sheet("Article audit")
    llms = (HERE.parents[1] / "llms.txt").read_text(encoding="utf-8")
    words = {"01": 1900, "02": 2000, "03": 2800, "04": 2300, "05": 2400, "06": 2200, "07": 1900, "08": 3700,
             "09": 3700, "10": 4400, "11": 2000, "12": 800, "13": 400, "14": 800}
    published = {"01": "2026-12-15", "02": "2026-12-07", "03": "2026-11-26", "04": "2026-11-23", "05": "2026-10-28",
                 "06": "2026-09-25", "07": "2026-09-17", "08": "2026-09-03", "09": "2026-08-24", "10": "2026-08-16",
                 "11": "2026-08-05", "12": "2026-07-04", "13": "2026-06-27", "14": "2026-05-30"}
    a_rows = []
    for d in drafts:
        n, url = d["num"], d["meta"]["Original URL"]
        a_rows.append([n, d["title"], url, d["meta"].get("Country", ""), d["meta"].get("Main keyword", ""),
                       dt.date.fromisoformat(published[n]), words[n], "Yes" if url in llms else "No",
                       WEEK.get(n, ""), d["meta"].get("Pre-publish checks", "")])
    write_sheet(audit, ["#", "Article", "URL", "Country", "Main keyword", "Published", "Words (approx.)",
                        "In llms.txt", "Syndication week", "Pre-publish checks"], a_rows,
                [5, 60, 58, 18, 40, 13, 10, 10, 10, 80], wrap_cols={2, 5, 10})
    for r in range(2, audit.max_row + 1):
        audit.cell(row=r, column=6).number_format = "dd mmm yyyy"
        audit.cell(row=r, column=3).hyperlink = audit.cell(row=r, column=3).value

    # Platforms
    plat = wb.create_sheet("Platforms")
    p_rows = [
        ["P0", "Google Search Console + Bing Webmaster Tools", "Measurement", "Shows which links search engines have found; Bing feeds Copilot and ChatGPT search", "n/a", "Use"],
        ["P0", "Google Business Profile", "Local listing", "Strongest local signal for setup-consultant searches and Maps", "Website link", "Use if eligible"],
        ["P0", "LinkedIn company page + founder profile", "Social / entity", "Main B2B channel; already in the site's sameAs", "nofollow", "Use"],
        ["P0", "Bing Places for Business", "Local listing", "Bing Maps; imports a verified Google profile", "Website link", "Use"],
        ["P1", "Medium", "Syndication", "Full copies with canonical link back; keeps internal links to service pages", "nofollow + canonical", "Use"],
        ["P1", "Quora", "Q&A", "Questions match the articles; answers rank and get cited by AI assistants", "nofollow (ugc)", "Use, with disclosure"],
        ["P1", "Crunchbase", "Company profile", "Read by knowledge panels, AI tools and investors", "Website link", "Use"],
        ["P1", "Apple Business Connect", "Local listing", "Apple Maps for iPhone users", "Website link", "Use if eligible"],
        ["P1", "Ajman Chamber of Commerce", "Citation", "HQ chamber directory", "Unknown", "Check"],
        ["P1", "Free zone partner programmes", "Partner listing", "Most relevant links for a setup consultancy", "Unknown", "Commercial decision"],
        ["P1", "Business media expert commentary", "Editorial", "Highest-value earned links; timely regulatory angles", "Editorial", "Use, never paid"],
        ["P2", "Substack", "Newsletter", "Monthly brief linking to articles", "nofollow", "Summaries only (no canonical setting)"],
        ["P2", "Journalist request platforms", "Editorial", "Reporter requests on GCC topics", "Editorial", "Selective"],
        ["P2", "Clutch", "Review directory", "B2B reviews", "Unknown", "Later"],
        ["P2", "Yellow Pages UAE, 2GIS", "Citation", "Name, address and phone consistency", "Unknown", "Free tiers only"],
        ["Skip", "PBNs, paid links, link exchanges", "Link spam", "Violates Google's spam policies", "—", "Never"],
        ["Skip", "Mass directory / bookmarking submissions", "Link spam", "Low quality, manipulative", "—", "Never"],
        ["Skip", "Comment, forum and Q&A link drops", "Link spam", "Spam; also breaks platform rules", "—", "Never"],
        ["Skip", "Spun or AI-rewritten article copies", "Scaled content abuse", "Duplicate, low-value content", "—", "Never"],
        ["Skip", "Keyword-stuffed press releases", "Link spam", "Manipulative anchors", "—", "Never"],
        ["Skip", "Self-written Wikipedia article", "Policy", "Conflict of interest; notability unlikely yet", "—", "Not now"],
    ]
    write_sheet(plat, ["Priority", "Platform", "Category", "Why", "Typical link", "Verdict"], p_rows,
                [9, 44, 18, 70, 20, 28], wrap_cols={2, 4, 6})

    # Read me
    readme = wb.create_sheet("Read me")
    notes = [
        ["How to use this tracker"],
        ["One row per link opportunity. Change Status and Date as things move; paste the live URL once published."],
        ["Nothing here has been posted, created or submitted. Every external action waits for your approval."],
        [""],
        ["Status", "Meaning"],
        ["Not started", "Nothing done yet"],
        ["Research", "Check eligibility, terms or whether the listing includes a website link"],
        ["Draft ready", "Copy is written (see Draft / asset); waiting for your approval"],
        ["Awaiting approval", "You are reviewing it"],
        ["Awaiting your sign-in", "Needs your account, password or verification code"],
        ["Submitted", "Sent or submitted; waiting for the platform or editor"],
        ["Live", "Published; add the live URL and the date"],
        ["Needs update", "Exists but needs the profile-kit details"],
        ["Rejected", "Declined by the platform or editor"],
        ["Skipped", "Deliberately not pursued; reason in Notes"],
        [""],
        ["Rules", ""],
        ["Anchor text", "Mix brand, descriptive titles and bare URLs; never repeat exact-match commercial phrases"],
        ["Quora", "Answer existing questions, disclose the affiliation, one link at most"],
        ["Medium", "Always with the canonical link to the original article"],
        ["LinkedIn", "Adapted versions only (no canonical tag); link to the full guide"],
        ["Paid placements", "Decline, or ensure rel=\"sponsored\"; never buy links"],
        ["Cadence", "Two or three articles a week; see the Week column"],
    ]
    for r in notes:
        readme.append(r)
    readme.column_dimensions["A"].width = 26
    readme.column_dimensions["B"].width = 90
    readme["A1"].font = Font(bold=True, size=14)
    for cell in (readme["A5"], readme["B5"], readme["A17"]):
        cell.font = Font(bold=True)

    wb.save(XLSX)
    return rows


def main() -> int:
    if XLSX.exists() and "--force" not in sys.argv:
        print(f"{XLSX.name} already exists and may hold your edits. Re-run with --force to rebuild it.", file=sys.stderr)
        return 1
    drafts = [parse_draft(p) for p in sorted(DRAFTS.glob("[0-9][0-9]-*.md"))]
    rows = build(drafts)
    with CSV_OUT.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(HEADERS)
        for r in rows:
            w.writerow([v.isoformat() if isinstance(v, dt.date) else v for v in r])
    print(f"Wrote {XLSX.name} ({len(rows)} tracker rows) and {CSV_OUT.name}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
