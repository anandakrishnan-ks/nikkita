#!/usr/bin/env python3
"""Render the regulatory update catalog into the hub and homepage."""

from datetime import date
from html import escape
import json
from pathlib import Path
import re


ROOT = Path(__file__).resolve().parents[1]
COUNTRIES = {
    "saudi-arabia": ("Saudi Arabia", "saudi-arabia"),
    "uae": ("UAE", "united-arab-emirates"),
    "bahrain": ("Bahrain", "bahrain"),
}


def render_date(value):
    parsed = date.fromisoformat(value)
    label = parsed.strftime("%d %b %Y").lstrip("0")
    return f'<time datetime="{parsed.isoformat()}">{label}</time>'


def render_update_link(url, label, title, *, icon, link_class=""):
    classes = f"bc-arrow-link {link_class}" if link_class else "bc-arrow-link"
    label = escape(label)
    return (
        f'<a class="{classes}" href="{escape(url)}" target="_blank" rel="noopener noreferrer" '
        f'aria-label="{label}. {escape(title)}. Opens in a new tab">'
        f'<i class="{icon}" aria-hidden="true"></i> <span>{label}</span></a>'
    )


def render_update_actions(update):
    title = update["title"]
    related_article = update.get("relatedArticle")
    linkedin_link = render_update_link(
        update["linkedinPostUrl"], "Read on LinkedIn", title,
        icon="lab la-linkedin-in", link_class="regulatory-linkedin-link",
    )
    links = [f"                  {linkedin_link}"]

    if related_article:
        blog_link = render_update_link(
            related_article["url"], "Related blog", related_article["label"],
            icon="las la-book-open", link_class="regulatory-blog-link",
        )
        links.append(f"                  {blog_link}")

    link_markup = "\n".join(links)
    return f'''
                <div class="regulatory-update-links">
{link_markup}
                </div>'''


def render_update_sources(update):
    references = update.get("references", [])
    if not references:
        return ""
    reference_markup = "\n".join(
        "                      " + render_update_link(
            reference["url"], reference["label"], update["title"], icon="las la-external-link-alt",
        )
        for reference in references
    )
    return f'''
                    <div class="regulatory-external-links" role="group" aria-label="External Links">
                      <span class="regulatory-external-links-label" aria-hidden="true">External Links</span>
{reference_markup}
                    </div>'''


def render_card_image(update):
    graphic = update.get("cardInfographic")
    if graphic:
        path = f'/assets/images/regulatory/{escape(graphic["file"])}'
        size = graphic["size"]
        alt = escape(graphic["alt"])
        return f'''
                    <img class="regulatory-update-image regulatory-update-graphic" src="{path}" width="{size}" height="{size}" alt="{alt}" loading="lazy" decoding="async" />'''

    image = update.get("cardImage")
    if not image:
        return ""
    path = f"/assets/images/regulatory/{escape(image)}"
    return f'''
                    <img class="regulatory-update-image" src="{path}-480.webp" srcset="{path}-480.webp 480w, {path}-800.webp 800w" sizes="(max-width: 780px) min(44vw, 232px), (max-width: 1180px) 22vw, 248px" width="800" height="400" alt="" loading="lazy" decoding="async" />'''


def render_update(update):
    slug = update["id"]
    country = update["country"]
    title = update["title"]
    category = update.get("category")
    topic = f' <span>{escape(category)}</span>' if category else ""
    country_label, _ = COUNTRIES[country]
    published = render_date(update["publishedDate"])
    summary = escape(update["summary"])
    excerpt = escape(update.get("cardSummary") or update["summary"])
    full_summary = f"\n                    <p>{summary}</p>" if summary != excerpt else ""
    sources = render_update_sources(update)
    details = ""
    if full_summary or sources:
        label = "Details &amp; official sources" if sources else "Regulation details"
        details = f'''
                <details class="regulatory-update-details">
                  <summary aria-label="{label}. {escape(title)}"><span><i class="las la-file-alt" aria-hidden="true"></i> {label}</span><i class="las la-angle-down regulatory-update-chevron" aria-hidden="true"></i></summary>
                  <div class="regulatory-update-copy">{full_summary}{sources}
                  </div>
                </details>'''

    timing = update.get("effectiveTiming", "")
    effective_date = update.get("effectiveDate")
    if effective_date and timing:
        raise ValueError(f"Use one effective date or timing for {slug}")
    effective = render_date(effective_date) if effective_date else escape(timing)
    facts = [
        ("Issuing authority", escape(update["authority"])),
        (update.get("publicationLabel", "Published"), published),
    ]
    if effective:
        facts.append((update.get("effectiveLabel", "Effective"), effective))
    fact_markup = "\n".join(
        f"                  <div><dt>{escape(label)}</dt> <dd>{value}</dd></div>"
        for label, value in facts
    )

    return f'''              <article class="regulatory-update" id="{slug}" aria-labelledby="{slug}-title" data-regulatory-update data-country="{country}">
                <div class="regulatory-update-body">
                  <div class="regulatory-update-overview">
                    <header>
                      <p class="regulatory-update-category"><span class="regulatory-update-country">{country_label}</span>{topic}</p>
                      <h4 id="{slug}-title">{escape(title)}</h4>
                    </header>
                    <p class="regulatory-update-excerpt">{excerpt}</p>{render_card_image(update)}
                  </div>
                  <p class="regulatory-update-takeaway"><strong>What to do next</strong> {escape(update["businessImpact"])}</p>
                </div>{details}
                <dl class="regulatory-update-facts">
{fact_markup}
                </dl>{render_update_actions(update)}
              </article>'''


def render_country(country, updates):
    label, flag = COUNTRIES[country]
    heading_id = f"regulatory-country-{country}"
    if updates:
        cards = "\n".join(render_update(update) for update in updates)
        contents = f'''            <div class="regulatory-card-grid">
{cards}
            </div>'''
    else:
        contents = f'            <p class="regulatory-empty">No regulatory updates for {label} yet.</p>'
    return f'''          <section class="regulatory-country" data-regulatory-country="{country}" aria-labelledby="{heading_id}">
            <h3 class="regulatory-country-heading" id="{heading_id}"><img src="/assets/icons/flags/{flag}.png" width="24" height="16" alt=""  loading="lazy" decoding="async" /> {label}</h3>
{contents}
          </section>'''


def render_home_link(update):
    slug = update["id"]
    title = escape(update["title"])
    return (
        f'                  <li><a href="/rules-and-regulations#{slug}">'
        f'<span class="custom-container"><span>{title}</span> '
        '<span aria-hidden="true">→</span></span></a></li>'
    )


def replace_list(source, label, markup):
    start = f"<!-- {label}:START -->"
    end = f"<!-- {label}:END -->"
    before, marker, section = source.partition(start)
    _, closing_marker, after = section.partition(end)
    if not marker or not closing_marker:
        raise ValueError(f"Missing {label} markers")
    indent = before.rsplit("\n", 1)[-1]
    return f"{before}{start}\n{markup}\n{indent}{end}{after}"


def main():
    updates = json.loads((ROOT / "tools/regulatory-updates.json").read_text(encoding="utf-8"))
    ids = [update["id"] for update in updates]
    if not ids or len(ids) != len(set(ids)) or any(not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", slug) for slug in ids):
        raise ValueError("Regulatory updates need unique, lowercase, hyphenated IDs")
    if any(update["country"] not in COUNTRIES for update in updates):
        raise ValueError("Every regulatory update needs a supported country")
    updates.sort(key=lambda update: update["publishedDate"], reverse=True)
    countries = "\n\n".join(
        render_country(country, [update for update in updates if update["country"] == country])
        for country in COUNTRIES
    )
    home_links = "\n".join(render_home_link(update) for update in updates)
    pages = {
        "rules-and-regulations.html": ("REGULATORY LIST", countries),
        "index.html": ("HOME REGULATORY LIST", home_links),
    }
    changes = {}
    for filename, (label, markup) in pages.items():
        page = ROOT / filename
        original = page.read_text(encoding="utf-8")
        updated = replace_list(original, label, markup)
        if updated != original:
            changes[page] = updated
    for page, markup in changes.items():
        page.write_text(markup, encoding="utf-8")
    print(f"Rendered {len(updates)} regulatory updates for the hub and homepage.")


if __name__ == "__main__":
    main()
