#!/usr/bin/env python3
"""Generate the local SEO dashboard (tools/seo/dashboards/seo-dashboard.html).

Two data layers, clearly separated:
  * Technical health — computed live from the repo via tools/audit-seo.py +
    tools/audit-site.py (status, page counts, schema counts, broken links, FAQs).
  * Performance — GSC/GA4/Backlinks. These need external credentials that are
    not available in this environment, so the dashboard renders explicit
    "not connected" placeholders instead of estimates. No fabricated metrics.

Run: python3 tools/seo/generate-dashboard.py
Output: tools/seo/dashboards/seo-dashboard.html (self-contained, open in browser).
"""
from __future__ import annotations
import json, subprocess, sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent / "dashboards/seo-dashboard.html"

def run_audit(seo):
    r = subprocess.run([sys.executable, str(ROOT / "tools/audit-seo.py")],
                       capture_output=True, text=True, cwd=ROOT)
    d = json.loads(r.stdout)
    ok = r.returncode == 0 and d["status"] == "pass"
    return ok, d

def run_site_audit_summary():
    r = subprocess.run([sys.executable, str(ROOT / "tools/audit-site.py")],
                       capture_output=True, text=True, cwd=ROOT, timeout=300)
    head = "\n".join(l for l in r.stdout.splitlines() if len(l) < 300)[:2000]
    broken = "0"
    import re
    for line in r.stdout.splitlines()[:4]:
        m = re.search(r'broken links:\s*(\d+)', line)
        if m:
            broken = m.group(1)
    missing_deps = "0"
    for line in r.stdout.splitlines()[:4]:
        if "Missing dependencies:" in line:
            missing_deps = line.split("Missing dependencies:")[-1].split(";")[0].strip()
    return {"broken": broken, "missing_deps": missing_deps, "head": head}

def render(seo_ok, seo, site):
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    schema = seo["schema_types"]
    cards = [
        ("Audit status", "PASS" if seo_ok else "FAIL", "ok" if seo_ok else "bad",
         f"{len(seo['errors'])} errors, {len(seo['warnings'])} warnings"),
        ("Public pages", str(seo["canonical_pages"]), "ok", "in sitemap + catalog"),
        ("FAQ schemas", str(schema.get("FAQPage", 0)), "ok", f"{seo['faq_answers_matched_to_visible_content']} answers matched to visible content"),
        ("BlogPosting", str(schema.get("BlogPosting", 0)), "ok", "articles with Article schema"),
        ("Broken internal links", site["broken"], "ok" if site["broken"] == "0" else "bad", "across all public pages"),
        ("Missing assets", site["missing_deps"], "ok" if site["missing_deps"] == "0" else "bad", "referenced but absent"),
        ("llms.txt", "present" if (ROOT/"llms.txt").is_file() else "missing", "ok" if (ROOT/"llms.txt").is_file() else "bad", f"{seo.get('llms_links', 0)} links verified"),
    ]
    card_html = "".join(
        f'<div class="card"><div class="label">{c[0]}</div>'
        f'<div class="value {c[2]}">{c[1]}</div><div class="sub">{c[3]}</div></div>'
        for c in cards)
    per_type = "".join(f"<tr><td>{k}</td><td>{v}</td></tr>" for k, v in sorted(schema.items()))
    html = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Nikki Advisory — SEO Dashboard</title>
<style>
:root {{ color-scheme: light; }}
body {{ font-family: -apple-system, 'Segoe UI', Roboto, Arial, sans-serif; margin: 0; background: #f6f4f0; color: #1c1a17; }}
.wrap {{ max-width: 900px; margin: 0 auto; padding: 32px 20px 64px; }}
h1 {{ color: #032d25; font-size: 26px; margin: 0 0 4px; }}
.meta {{ color: #777; font-size: 13px; margin-bottom: 24px; }}
.grid {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(210px, 1fr)); gap: 14px; margin-bottom: 28px; }}
.card {{ background: #fff; border: 1px solid #e7e2d8; border-radius: 10px; padding: 16px; }}
.card .label {{ font-size: 12px; letter-spacing: .04em; text-transform: uppercase; color: #8a8578; }}
.card .value {{ font-size: 30px; font-weight: 700; color: #032d25; margin: 6px 0 2px; }}
.card .value.bad {{ color: #9a2b1d; }}
.card .sub {{ font-size: 12px; color: #777; }}
section {{ background: #fff; border: 1px solid #e7e2d8; border-radius: 10px; padding: 20px; margin-bottom: 20px; }}
h2 {{ color: #032d25; font-size: 18px; margin: 0 0 12px; }}
table {{ border-collapse: collapse; font-size: 14px; }}
td {{ padding: 6px 14px 6px 0; border-bottom: 1px solid #f0ede5; }}
.unconnected {{ background: #fbf7ee; border: 1px dashed #d8c9a3; border-radius: 10px; padding: 20px; margin-bottom: 20px; }}
.unconnected h2 {{ color: #7a6a3d; }}
ul {{ margin: 0; padding-left: 18px; }} li {{ margin: 6px 0; font-size: 14px; }}
.placeholder {{ display: inline-block; background: #f0ead9; border-radius: 6px; padding: 2px 10px; font-size: 12px; color: #7a6a3d; }}
pre {{ background: #faf9f6; border: 1px solid #ece8de; border-radius: 8px; padding: 14px; font-size: 12px; overflow: auto; }}
</style></head><body><div class="wrap">
<h1>Nikki Advisory — SEO &amp; GEO Dashboard</h1>
<div class="meta">Generated {now} · technical layer computed live from the repository · performance layer requires GSC/GA4/backlink tool access</div>
<div class="grid">{card_html}</div>
<section><h2>Structured data inventory (live)</h2><table>{per_type}</table></section>
<div class="unconnected"><h2>Performance layer — not connected</h2>
<p>The following live metrics are shown as placeholders because this environment has <strong>no Google Search Console, GA4 or backlink-tool access</strong>. Figures are deliberately NOT estimated here; they are filled in once credentials or a connector are provided. Measured values only — no fabrication.</p>
<ul>
<li>Organic sessions / users / conversions <span class="placeholder">awaiting GA4</span></li>
<li>Search impressions / clicks / avg position / CTR <span class="placeholder">awaiting GSC</span></li>
<li>Indexed pages (live index) <span class="placeholder">awaiting GSC</span></li>
<li>Backlinks / referring domains / DA-DR <span class="placeholder">awaiting Ahrefs/Semrush</span></li>
<li>Core Web Vitals (field data) <span class="placeholder">awaiting CrUX / GSC</span></li>
<li>AI-search visibility (AI Overviews, Perplexity, ChatGPT Search mentions) <span class="placeholder">not directly measurable — tracked via manual checks + brand mentions</span></li>
</ul></div>
<section><h2>Site audit summary (live)</h2><pre>{site['head']}</pre></section>
</div></body></html>"""
    OUT.write_text(html, encoding="utf-8")
    print(f"wrote {OUT.relative_to(ROOT)}")

def main():
    seo_ok, seo = run_audit(True)
    site = run_site_audit_summary()
    render(seo_ok, seo, site)

if __name__ == "__main__":
    main()
