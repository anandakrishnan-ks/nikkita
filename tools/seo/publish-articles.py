#!/usr/bin/env python3
"""Publish drafted article packages (tools/seo/drafts/article_*.py) into the blog system.

Each package defines: slug, title, h1, desc, section, section_href, publish/modified,
keywords, toc [(id, label)...], content (HTML fragment using bd-* classes), faqs [(q, a)...].

The generator clones the established blog skeleton (template article), swaps the
article-specific head lines + JSON-LD, builds the bd-article region (cover, header,
content, FAQ section, closing) and the bd-aside (per-article TOC + refreshed category
counts), registers the page in tools/seo-config.json and inserts listing cards.

After running, execute:  python3 tools/update-seo.py
(regenerates all metadata, sitemap, feed, llms.txt and the homepage carousel).
Idempotent: existing slugs are skipped unless --force is passed.
"""
from __future__ import annotations
import argparse, importlib.util, json, math, re
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TEMPLATE = ROOT / "blog/uae-golden-residency-2026.html"
DRAFTS = Path(__file__).resolve().parent / "drafts"
BANNER_ABS = "/assets/images/blogs/shared/insights-banner-2172.webp"
BANNER_CARD = "assets/images/blogs/shared/insights-banner-960.webp"
BANNER_SRCSREL = ("../assets/images/blogs/shared/insights-banner-mobile-640.webp 640w, "
                  "../assets/images/blogs/shared/insights-banner-960.webp 960w, "
                  "../assets/images/blogs/shared/insights-banner-2172.webp 2172w")
BANNER_DIMS = (2172, 724)

def load_packages():
    pkgs = []
    for f in sorted(DRAFTS.glob("article_*.py")):
        spec = importlib.util.spec_from_file_location(f.stem, f)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        pkgs.append(mod.ARTICLE)
    return pkgs

def words_count(html):
    return len(re.findall(r"[A-Za-z0-9’'']+", re.sub(r"<[^>]+>", " ", html)))

def human_date(iso):
    return date.fromisoformat(iso).strftime("%d %B %Y").lstrip("0")

def build_region(a):
    wc = words_count(a["content"]) + sum(len(q.split()) + len(ans.split()) for q, ans in a["faqs"])
    minutes = max(3, math.ceil(wc / 180))
    # --- head JSON-LD (BlogPosting node; update-seo.py re-keys and preserves it)
    blob = {"@context": "https://schema.org", "@graph": [{
        "@type": "BlogPosting", "headline": a["h1"], "description": a["desc"],
        "image": "https://nikkiadvisory.com" + BANNER_ABS,
        "datePublished": a["publish"], "dateModified": a["modified"],
        "inLanguage": "en", "wordCount": wc, "timeRequired": f"PT{minutes}M",
        "articleSection": a["section"], "keywords": a["keywords"],
    }]}
    jsonld = ('<script type="application/ld+json">'
              + json.dumps(blob, ensure_ascii=False, separators=(",", ":")) + "</script>")

    # --- anchor the first TOC id to the "short answer" callout if no element carries it
    content = a["content"]
    content_ids = set(re.findall(r'id="([a-z0-9-]+)"', content)) | {a["toc"][-1][0]}
    if a["toc"][0][0] not in content_ids:
        content = re.sub(r'<p class="bd-callout bd-callout--clarification">',
                         '<p class="bd-callout bd-callout--clarification" id="' + a["toc"][0][0] + '">',
                         content, count=1)
    m = re.search(r'(?:<p class="bd-closing">.*?</p>)+\s*<p class="bd-contact-line">.*?</p>\s*<p class="bd-source">.*?</p>\s*$', content, re.S)
    closing_block = m.group(0) if m else ""
    body = content[:m.start()] if m else content

    # --- FAQ section (nested inside <article class="bd-content">, matching the template)
    faq_id = a["toc"][-1][0]  # e.g. "mvs-faq-title"
    faq_items = []
    for i, (q, ans) in enumerate(a["faqs"], 1):
        faq_items.append(
            '          <details class="bd-faq-item">\n'
            f'            <summary>{i:02d}. {q}</summary>\n'
            f'            <div class="bd-faq-answer"><p>{ans}</p></div>\n'
            '          </details>')
    faq_section = ('        <section class="bd-faq" aria-labelledby="' + faq_id + '">\n'
                   f'          <h2 id="{faq_id}">Frequently Asked Questions</h2>\n'
                   + "\n".join(faq_items) + "\n        </section>")

    cover = ('      <figure class="bd-cover"><img src="' + BANNER_ABS + '" alt="' + a["h1"] + '" '
            'loading="lazy" srcset="' + BANNER_SRCSREL + '" sizes="(max-width: 900px) calc(100vw - 32px), 760px" '
            f'width="{BANNER_DIMS[0]}" height="{BANNER_DIMS[1]}" decoding="async" /></figure>')
    header = (f'      <header class="bd-article-header"><span class="bd-kicker">{a["section"]}</span>'
              f'<h1>{a["h1"]}</h1><div class="bd-meta">'
              f'<span>By NIKKI ADVISORY | UAE &middot; Saudi Arabia &middot; Bahrain | Clarity Shapes Decisions.</span>'
              f'<time datetime="{a["publish"]}">{human_date(a["publish"])}</time>'
              f'<span>{minutes} min read</span></div></header>')
    region = ('<section class="bd-article"><div class="bd-container bd-article-grid"><div class="bd-main">\n'
              + cover + "\n" + header + '\n      <article class="bd-content">\n'
              + body.rstrip() + "\n" + faq_section + "\n" + closing_block.rstrip()
              + '\n      </article>\n    </div>')
    # --- aside: per-article TOC + category nav with refreshed counts
    toc_links = "".join(f'<a href="#{i}">{lab}</a>' for i, lab in a["toc"])
    region += "\n" + aside_block(a)
    region += "\n    </div></section>"
    return region, jsonld, minutes

def aside_block(a):
    # category counts: 12 existing + 8 new, split by section
    new_counts = {"All Blogs": 8, "uae": 6, "ksa": 1, "bh": 1}
    base = {"All Blogs": 12, "uae": 3, "ksa": 8, "bh": 1}
    cats = [
        ("All Blogs", "../blogs", "All Blogs"),
        ("United Arab Emirates", "../blogs-uae", "uae"),
        ("Saudi Arabia", "../blogs-saudi-arabia", "ksa"),
        ("Bahrain", "../blogs-bahrain", "bh"),
    ]
    rows = []
    for name, href, key in cats:
        total = base[key] + new_counts[key]
        label = f"{name} ({total} blog{'s' if total != 1 else ''})"
        cur = (key == "uae" and a["section"] == "United Arab Emirates") or \
              (key == "ksa" and a["section"] == "Saudi Arabia") or \
              (key == "bh" and a["section"] == "Bahrain")
        cur_attr = ' aria-current="location"' if cur else ""
        rows.append(f'<a href="{href}" aria-label="{label}"{cur_attr}>'
                    f'<span class="bd-category-name">{name}</span>'
                    f'<span class="bd-category-count" aria-hidden="true">{total}</span></a>')
    toc_links = "".join(f'<a href="#{i}">{lab}</a>' for i, lab in a["toc"])
    return ('<aside class="bd-aside"><nav class="bd-toc" aria-label="Blog sections"><strong>Blog sections</strong>'
            + toc_links + '</nav><nav class="bd-categories" aria-label="Blog categories"><strong>Categories</strong>'
            + "".join(rows) + "</nav></aside>")

def head_replacements(pre, a, jsonld, minutes):
    pre = re.sub(r"<title>.*?</title>", "<title>" + a["title"] + "</title>", pre, count=1, flags=re.S)
    pre = re.sub(r'<meta name="description" content="[^"]*"',
                 '<meta name="description" content="' + a["desc"] + '"', pre, count=1)
    pre = re.sub(r'<meta property="article:published_time" content="[^"]*"',
                 f'<meta property="article:published_time" content="{a["publish"]}"/>', pre, count=1)
    pre = re.sub(r'<meta property="article:modified_time" content="[^"]*"',
                 f'<meta property="article:modified_time" content="{a["modified"]}"/>', pre, count=1)
    pre = re.sub(r'<meta property="article:section" content="[^"]*"',
                 f'<meta property="article:section" content="{a["section"]}"/>', pre, count=1)
    # Replace the template's JSON-LD block with this article's (update-seo.py preserves the BlogPosting node)
    pre = re.sub(r'<script type="application/ld\+json">.*?</script>', jsonld, pre, count=1, flags=re.S)
    return pre

def card_for(a):
    title = re.sub(r"\s*\|\s*Nikki Advisory$", "", a["title"])
    href = f"blog/{a['slug']}"
    excerpt = a["desc"].split(". ")[0] + "."
    return (f'\n              <article class="bc-story-card">\n'
            f'                <a class="bc-story-image" href="{href}"><img src="{BANNER_CARD}" alt="{a["h1"]}" '
            f'loading="lazy" decoding="async" width="960" height="320" /></a>\n'
            f'                <div class="bc-story-card-body">\n'
            f'                  <div class="bc-story-meta"><a class="bc-story-category" href="{a["section_href"]}">{a["section"]}</a>'
            f'<time datetime="{a["publish"]}">{human_date(a["publish"])}</time></div>\n'
            f'                  <h2><a href="{href}">{title}</a></h2>\n'
            f'                  <p>{excerpt}</p>\n'
            f'                  <a class="bc-arrow-link" href="{href}">Read the blog <i class="las la-arrow-right" aria-hidden="true"></i></a>\n'
            f'                </div>\n'
            f'              </article>')

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()

    tpl = TEMPLATE.read_text(encoding="utf-8")
    bd_start = tpl.find('<section class="bd-article"')
    blog_aside_open = tpl.find('<aside class="bd-aside">')
    blog_aside_close = tpl.find('</aside>', blog_aside_open) + len('</aside>')
    bd_section_close = tpl.find('</section>', blog_aside_close) + len('</section>')
    PRE = tpl[:bd_start]
    POST = tpl[bd_section_close:]

    pkgs = load_packages()
    cfg_path = ROOT / "tools/seo-config.json"
    cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
    cfg_changed = False
    for a in pkgs:
        route = f"/blog/{a['slug']}"
        if route not in cfg["pages"]:
            cfg["pages"][route] = {"parent": "/blogs", "title": a["title"]}
            cfg_changed = True
            print("  registered", route, "in seo-config.json")
    if cfg_changed:
        cfg_path.write_text(json.dumps(cfg, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    listings = {"blogs.html": [], "blogs-uae.html": [], "blogs-saudi-arabia.html": [], "blogs-bahrain.html": []}
    for a in pkgs:
        listings["blogs.html"].append(a)
        key = {"United Arab Emirates": "blogs-uae.html", "Saudi Arabia": "blogs-saudi-arabia.html",
               "Bahrain": "blogs-bahrain.html"}.get(a["section"])
        if key:
            listings[key].append(a)

    for a in pkgs:
        out = ROOT / "blog" / f"{a['slug']}.html"
        if out.exists() and not args.force:
            print("skip (exists):", out.name)
            continue
        region, jsonld, minutes = build_region(a)
        pre = head_replacements(PRE, a, jsonld, minutes)
        out.write_text(pre + region + POST, encoding="utf-8")
        print("wrote", out.relative_to(ROOT), f"({minutes} min read)")

    for fname, cards in listings.items():
        if not cards:
            continue
        p = ROOT / fname
        t = p.read_text(encoding="utf-8")
        # Only insert cards whose article is not already referenced on this page.
        to_add = [c for c in cards if f"blog/{c['slug']}" not in t]
        if not to_add:
            print(f"cards already present in {fname}"); continue
        # Anchor: the FIRST card in the grid (cards render newest-first, so insert above it).
        # For the single-card Bahrain grid there is still a first card to anchor above.
        anchor = '<article class="bc-story-card">'
        idx = t.find(anchor)
        if idx < 0:
            print(f"  WARN: no card anchor in {fname}"); continue
        block = "\n".join(card_for(c) for c in to_add)
        t = t[:idx] + block + "\n" + t[idx:]
        p.write_text(t, encoding="utf-8")
        print(f"inserted {len(to_add)} card(s) into {fname} (skipped {len(cards)-len(to_add)} already present)")

    print("\nDONE. Next: python3 tools/update-seo.py && python3 tools/audit-seo.py")

if __name__ == "__main__":
    main()
