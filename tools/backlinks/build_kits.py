#!/usr/bin/env python3
"""Build Medium copies and copy-paste kits for the NIKKI Advisory backlink programme.

Reads   blog/<slug>.html                 (the live articles)
        tools/backlinks/drafts/NN-<slug>.md (hand-written LinkedIn / Medium / Quora drafts)
Writes  tools/backlinks/medium/NN-<slug>.md (full article text, Medium-ready, canonical noted)
        tools/backlinks/paste/NN-<slug>.html and paste/index.html (open in a browser, copy buttons)

Standard library only. Safe to re-run: outputs are regenerated from the sources each time.
Run from the repository root:  python3 tools/backlinks/build_kits.py
"""
from __future__ import annotations

import html
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BLOG = ROOT / "blog"
HERE = Path(__file__).resolve().parent
DRAFTS = HERE / "drafts"
MEDIUM = HERE / "medium"
PASTE = HERE / "paste"
SITE = "https://nikkiadvisory.com"

# Editorial changes made to the Medium copy relative to the live article.
# Each entry: (regex, replacement, note shown in the publishing header).
EDITS: dict[str, list[tuple[str, str, str]]] = {
    "misa-license-operational-readiness": [
        (r"Saudi Arabia's investment momentum right now is real\..*?re-enter twice\.",
         "Saudi Arabia's investment momentum is real, and the reforms behind it are visible and "
         "accelerating. This is not a market you can afford to enter badly or have to re-enter twice.",
         "Removed unsourced FDI figures from the 'investment momentum' paragraph."),
        (r"By the first half of 2024, 184 multinational companies had already relocated their regional "
         r"headquarters to Saudi Arabia\.\s*",
         "", "Removed the unsourced '184 multinational companies' figure."),
    ],
    "saudi-ai-market-entry": [
        (r"Saudi Arabia announced \$14\.9 billion in AI investments at LEAP 2025 alone\.\s*", "",
         "Removed the unsourced LEAP 2025 investment figure."),
    ],
    "saudi-entry-strategic-decisions": [
        (r"In 2025 alone, AI companies secured USD 9\.1 billion through 70 investment deals, while "
         r"transformational projects including NEOM, The Red Sea Project and Diriyah continued moving "
         r"from planning into active execution\.\s*", "",
         "Removed the unsourced 'USD 9.1 billion through 70 deals' sentence."),
    ],
    "sama-licensing-fintech": [
        (r"Saudi Arabia's fintech sector reached 301 fintech companies by the end of 2025\.\s*", "",
         "Removed the unsourced '301 fintech companies' figure."),
    ],
}

VOID = {"br", "img", "hr", "input", "meta", "link", "source", "wbr", "col", "area", "base", "embed", "track"}
SKIP = {"script", "style", "svg", "noscript", "button", "form"}
BLOCK = {"p", "h2", "h3", "h4", "li", "summary", "dt", "dd", "figcaption"}
B_ON, B_OFF, E_ON, E_OFF, L_ON, L_MID, L_OFF = "\x01", "\x02", "\x03", "\x04", "\x05", "\x06", "\x07"


def absolute(href: str) -> str:
    if href.startswith(("http://", "https://", "mailto:", "tel:")):
        return href
    if href.startswith("/"):
        return SITE + href
    return SITE + "/" + href.lstrip("./")


class ArticleParser(HTMLParser):
    """Turn the article body (<article class="bd-content">) into markdown lines."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.inside = False
        self.stack: list[tuple[str, set[str]]] = []
        self.skip = 0
        self.quote = 0
        self.buf: list[str] = []
        self.kind: str | None = None
        self.lists: list[list] = []  # [type, counter]
        self.table: list[list[str]] | None = None
        self.header_rows = 0
        self.cell: list[str] | None = None
        self.in_thead = False
        self.lines: list[str] = []

    # -- helpers -------------------------------------------------------------
    def emit(self, line: str) -> None:
        self.lines.append(line)

    def inline(self, raw: str) -> str:
        t = re.sub(r"\s+", " ", raw).strip()
        t = re.sub(B_ON + r"\s*(.*?)\s*" + B_OFF, lambda m: f"**{m.group(1)}**" if m.group(1) else "", t)
        t = re.sub(E_ON + r"\s*(.*?)\s*" + E_OFF, lambda m: f"*{m.group(1)}*" if m.group(1) else "", t)
        t = re.sub(L_ON + r"(.*?)" + L_MID + r"\s*(.*?)\s*" + L_OFF,
                   lambda m: f"[{m.group(2)}]({m.group(1)})" if m.group(2) else "", t)
        t = re.sub("[" + B_ON + B_OFF + E_ON + E_OFF + L_ON + L_MID + L_OFF + "]", "", t)
        return t.replace("** **", " ").strip()

    def flush(self) -> None:
        if self.cell is not None:
            return  # table cells collect separately
        text = self.inline("".join(self.buf))
        self.buf = []
        kind, self.kind = self.kind, None
        if not text:
            return
        if self.quote and kind not in ("h2", "h3", "h4"):
            self.emit("> " + text)
            self.emit("")
            return
        if kind in ("h2", "h3", "h4"):
            self.emit("#" * int(kind[1]) + " " + text)
        elif kind == "summary":
            self.emit("### " + text)
        elif kind == "li":
            if self.lists and self.lists[-1][0] == "ol":
                self.lists[-1][1] += 1
                self.emit(f"{self.lists[-1][1]}. {text}")
            else:
                self.emit("- " + text)
            return  # keep list items contiguous
        else:
            self.emit(text)
        self.emit("")

    # -- parser callbacks ----------------------------------------------------
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        classes = set((a.get("class") or "").split())
        if not self.inside:
            if tag == "article" and "bd-content" in classes:
                self.inside = True
                self.stack = [("article", classes)]
            return
        if tag not in VOID:
            self.stack.append((tag, classes))
        if tag in SKIP:
            self.skip += 1
            return
        if self.skip:
            return
        if tag == "br":
            (self.cell if self.cell is not None else self.buf).append(" ")
            return
        if tag == "table":
            self.flush()
            self.table, self.header_rows = [], 0
        elif tag == "thead":
            self.in_thead = True
        elif tag == "tr" and self.table is not None:
            self.table.append([])
            if self.in_thead:
                self.header_rows += 1
        elif tag in ("td", "th") and self.table is not None:
            self.cell = []
            if tag == "th" and not self.in_thead and len(self.table) == 1:
                self.header_rows = max(self.header_rows, 1)
        elif tag in ("ul", "ol"):
            self.flush()
            self.lists.append([tag, 0])
        elif "bd-callout" in classes and tag in ("div", "p"):
            self.flush()
            self.quote += 1
            self.kind = "p"
        elif tag in BLOCK:
            self.flush()
            self.kind = tag
        elif tag in ("strong", "b"):
            (self.cell if self.cell is not None else self.buf).append(B_ON)
        elif tag in ("em", "i"):
            (self.cell if self.cell is not None else self.buf).append(E_ON)
        elif tag == "a" and a.get("href") and not a["href"].startswith("#"):
            (self.cell if self.cell is not None else self.buf).append(L_ON + absolute(a["href"]) + L_MID)

    def handle_endtag(self, tag):
        if not self.inside:
            return
        if tag in VOID:
            return
        # pop to the matching open tag (tolerates sloppy markup)
        idx = next((i for i in range(len(self.stack) - 1, -1, -1) if self.stack[i][0] == tag), None)
        if idx is None:
            return
        popped = self.stack[idx:]
        del self.stack[idx:]
        for ptag, pclasses in reversed(popped):
            self._close(ptag, pclasses)
        if not self.stack:
            self.flush()
            self.inside = False

    def _close(self, tag, classes):
        if tag in SKIP:
            self.skip = max(0, self.skip - 1)
            return
        if self.skip:
            return
        target = self.cell if self.cell is not None else self.buf
        if tag in ("strong", "b"):
            target.append(B_OFF)
        elif tag in ("em", "i"):
            target.append(E_OFF)
        elif tag == "a":
            target.append(L_OFF)
        elif tag in ("td", "th") and self.cell is not None and self.table is not None:
            self.table[-1].append(self.inline("".join(self.cell)))
            self.cell = None
        elif tag == "thead":
            self.in_thead = False
        elif tag == "table" and self.table is not None:
            self._emit_table()
            self.table = None
        elif tag in ("ul", "ol"):
            self.flush()
            if self.lists:
                self.lists.pop()
            self.emit("")
        elif "bd-callout" in classes and tag in ("div", "p"):
            self.flush()
            self.quote = max(0, self.quote - 1)
        elif tag in BLOCK:
            self.flush()

    def handle_data(self, data):
        if self.inside and not self.skip:
            (self.cell if self.cell is not None else self.buf).append(data)

    def _emit_table(self):
        rows = [r for r in self.table if any(c.strip() for c in r)]
        if not rows:
            return
        head = rows[0] if self.header_rows else []
        body = rows[1:] if self.header_rows else rows
        for r in body:
            parts = []
            for i, cell in enumerate(r):
                if not cell:
                    continue
                label = head[i] if i < len(head) and head[i] else ""
                parts.append(f"**{label}:** {cell}" if label else cell)
            self.emit("- " + " · ".join(parts))
        self.emit("")


def article_markdown(slug: str) -> tuple[str, list[str]]:
    p = ArticleParser()
    p.feed((BLOG / f"{slug}.html").read_text(encoding="utf-8"))
    md = "\n".join(p.lines)
    md = re.sub(r"\n{3,}", "\n\n", md).strip()
    notes = []
    for pattern, repl, note in EDITS.get(slug, []):
        md, n = re.subn(pattern, repl, md, flags=re.S)
        if n:
            notes.append(note)
        else:
            print(f"  ! {slug}: edit not applied (pattern not found): {note}", file=sys.stderr)
    return md, notes


# -- drafts ------------------------------------------------------------------
def parse_draft(path: Path) -> dict:
    text = path.read_text(encoding="utf-8")
    num, slug = path.stem.split("-", 1)
    title = re.match(r"#\s*\d+\s*·\s*(.+)", text).group(1).strip()
    meta = dict(re.findall(r"^- \*\*(.+?):\*\* (.+)$", text.split("\n## ", 1)[0], flags=re.M))
    sections = {}
    for chunk in text.split("\n## ")[1:]:
        name, _, body = chunk.partition("\n")
        sections[name.strip()] = body.strip()
    d = {"num": num, "slug": slug, "title": title, "meta": meta, "post": "", "article_name": "",
         "headline": "", "article": "", "medium": {}, "quora": []}
    for name, body in sections.items():
        low = name.lower()
        if low == "linkedin post":
            d["post"] = body
        elif low.startswith("linkedin"):
            d["article_name"] = name
            m = re.match(r"\*\*Headline:\*\*\s*(.+)\n", body)
            if m:
                d["headline"] = m.group(1).strip()
                body = body[m.end():].strip()
            d["article"] = body
        elif low == "medium":
            d["medium"] = dict(re.findall(r"^- \*\*(.+?):\*\* (.+)$", body, flags=re.M))
        elif low.startswith("quora"):
            for q in body.split("### ")[1:]:
                question, _, answer = q.partition("\n")
                d["quora"].append((re.sub(r"^Q\d+:\s*", "", question.strip()), answer.strip()))
    return d


# -- minimal markdown -> HTML ------------------------------------------------
def md_inline(text: str) -> str:
    tokens: list[str] = []

    def keep(s: str) -> str:
        tokens.append(s)
        return f"\x00{len(tokens) - 1}\x00"

    t = html.escape(text, quote=False)
    t = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)",
               lambda m: keep(f'<a href="{html.escape(m.group(2))}">{m.group(1)}</a>'), t)
    t = re.sub(r"(https?://[^\s<\x00]+[^\s<\x00.,;:)])",
               lambda m: keep(f'<a href="{m.group(1)}">{m.group(1)}</a>'), t)
    t = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t)
    t = re.sub(r"(?<![*\w])\*(?!\s)(.+?)(?<!\s)\*(?![*\w])", r"<em>\1</em>", t)
    return re.sub(r"\x00(\d+)\x00", lambda m: tokens[int(m.group(1))], t)


def md_to_html(md: str) -> str:
    out, para, items, quote = [], [], None, []
    list_tag = None

    def close():
        nonlocal para, items, quote, list_tag
        if para:
            out.append("<p>" + "<br>".join(md_inline(x) for x in para) + "</p>")
            para = []
        if items is not None:
            out.append(f"<{list_tag}>" + "".join(f"<li>{md_inline(i)}</li>" for i in items) + f"</{list_tag}>")
            items, list_tag = None, None
        if quote:
            out.append("<blockquote><p>" + "<br>".join(md_inline(x) for x in quote) + "</p></blockquote>")
            quote = []

    for line in md.splitlines():
        s = line.rstrip()
        if not s.strip():
            close()
            continue
        h = re.match(r"^(#{1,4})\s+(.*)", s)
        ul = re.match(r"^[-•]\s+(.*)", s)
        ol = re.match(r"^\d+\.\s+(.*)", s)
        if h:
            close()
            lvl = len(h.group(1)) + 1 if len(h.group(1)) < 4 else 4
            out.append(f"<h{lvl}>{md_inline(h.group(2))}</h{lvl}>")
        elif s.strip() == "---":
            close()
            out.append("<hr>")
        elif s.startswith("> "):
            if para or items is not None:
                close()
            quote.append(s[2:])
        elif ul or ol:
            tag = "ul" if ul else "ol"
            if para or quote or (items is not None and list_tag != tag):
                close()
            if items is None:
                items, list_tag = [], tag
            items.append((ul or ol).group(1))
        else:
            if items is not None or quote:
                close()
            para.append(s.strip())
    close()
    return "\n".join(out)


# -- outputs -----------------------------------------------------------------
COUNTRY_PAGE = {
    "United Arab Emirates": ("UAE business setup guide", f"{SITE}/business-setup-uae"),
    "Saudi Arabia": ("Saudi Arabia business setup", f"{SITE}/saudi-arabia"),
    "Bahrain": ("Bahrain company formation", f"{SITE}/bahrain"),
}


def opening(d: dict) -> str:
    return f"*Originally published on [NIKKI Advisory]({d['meta'].get('Original URL', '')}).*"


def closing(d: dict) -> str:
    url = d["meta"].get("Original URL", "")
    label, page_url = COUNTRY_PAGE.get(d["meta"].get("Country", ""), ("business setup services", SITE + "/services"))
    return (f"*This article first appeared on [nikkiadvisory.com]({url}). NIKKI Advisory supports business setup, "
            f"structuring and compliance across the UAE, Saudi Arabia and Bahrain; see our [{label}]({page_url}). "
            "Requirements vary by activity and authority; confirm the current position with the relevant authority before acting.*")


def medium_file(d: dict, body: str, notes: list[str]) -> str:
    url = d["meta"].get("Original URL", f"{SITE}/blog/{d['slug']}")
    edits = "".join(f"\n>   - {n}" for n in notes) if notes else " none."
    return f"""# Medium copy: {d['medium'].get('Title', d['title'])}

> **Publishing note (not part of the story).**
> 1. Preferred: go to https://medium.com/p/import, paste `{url}` and import. Medium sets the canonical link to the original and keeps the original date.
> 2. If the import fails or breaks the formatting: open `paste/{d['num']}-{d['slug']}.html` in a browser, copy the Medium body, paste it into a new story, then Story settings → Advanced settings → Customize canonical link → `{url}`.
> 3. Title, subtitle and tags are in `drafts/{d['num']}-{d['slug']}.md`. Medium has no tables, so the article's tables appear as lists.
> 4. Editorial changes from the site version:{edits}

---

{opening(d)}

{body}

---

{closing(d)}
"""


CSS = """
:root{--ink:#1f1d1a;--muted:#6b645a;--gold:#a8823a;--ivory:#fbf8f1;--line:#e7dfcf}
*{box-sizing:border-box}body{margin:0;background:var(--ivory);color:var(--ink);font:16px/1.6 -apple-system,"Segoe UI",Montserrat,Arial,sans-serif}
main{max-width:860px;margin:0 auto;padding:32px 20px 80px}h1{font-family:Marcellus,Georgia,serif;font-weight:400;font-size:30px;line-height:1.25;margin:.2em 0}
.meta{color:var(--muted);font-size:14px}.meta a{color:var(--gold)}section.card{background:#fff;border:1px solid var(--line);border-radius:10px;padding:20px 22px;margin:22px 0}
section.card>h2{font-family:Marcellus,Georgia,serif;font-weight:400;margin:0 0 10px;font-size:22px;display:flex;justify-content:space-between;align-items:center;gap:12px}
.row{display:flex;gap:10px;align-items:baseline;flex-wrap:wrap;margin:6px 0}.label{font-size:12px;text-transform:uppercase;letter-spacing:.06em;color:var(--muted);min-width:90px}
button{font:inherit;font-size:13px;border:1px solid var(--gold);background:var(--gold);color:#fff;border-radius:6px;padding:5px 12px;cursor:pointer;white-space:nowrap}
button.ghost{background:#fff;color:var(--gold)}button.done{background:#2f6b3a;border-color:#2f6b3a;color:#fff}
pre.plain{white-space:pre-wrap;font:inherit;background:var(--ivory);border:1px solid var(--line);border-radius:8px;padding:14px;margin:8px 0}
.rich{border:1px solid var(--line);border-radius:8px;padding:6px 16px;background:#fff;max-height:520px;overflow:auto}.rich h2,.rich h3,.rich h4{font-family:Georgia,serif}
.note{font-size:14px;color:var(--muted);background:var(--ivory);border-left:3px solid var(--gold);padding:8px 12px;margin:10px 0}
blockquote{border-left:3px solid var(--line);margin:1em 0;padding-left:12px;color:#3c3832}nav.pager{display:flex;justify-content:space-between;margin-top:30px}nav a{color:var(--gold)}
table.idx{width:100%;border-collapse:collapse;background:#fff}table.idx td,table.idx th{border-bottom:1px solid var(--line);padding:8px;text-align:left;font-size:14px;vertical-align:top}
"""

JS = """
function flash(b,ok){const t=b.textContent;b.textContent=ok?'Copied':'Select and copy manually';b.classList.add('done');setTimeout(()=>{b.textContent=t;b.classList.remove('done')},1600)}
function selectCopy(el){const r=document.createRange();r.selectNodeContents(el);const s=getSelection();s.removeAllRanges();s.addRange(r);let ok=false;try{ok=document.execCommand('copy')}catch(e){}s.removeAllRanges();return ok}
async function copyBlock(id,b,mode){const el=document.getElementById(id);try{
 if(mode==='plain'&&navigator.clipboard){await navigator.clipboard.writeText(el.innerText);return flash(b,true)}
 if(mode==='rich'&&navigator.clipboard&&window.ClipboardItem){await navigator.clipboard.write([new ClipboardItem({'text/html':new Blob([el.innerHTML],{type:'text/html'}),'text/plain':new Blob([el.innerText],{type:'text/plain'})})]);return flash(b,true)}
}catch(e){} flash(b,selectCopy(el))}
"""


def page(title: str, body: str) -> str:
    return (f'<!DOCTYPE html>\n<html lang="en-GB"><head><meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<meta name="robots" content="noindex, nofollow"><title>{html.escape(title)}</title>'
            f"<style>{CSS}</style></head><body><main>{body}</main><script>{JS}</script></body></html>\n")


def btn(target: str, mode: str, label: str = "Copy") -> str:
    return f'<button onclick="copyBlock(\'{target}\',this,\'{mode}\')">{label}</button>'


def kit_html(d: dict, medium_body: str, prev: dict | None, nxt: dict | None) -> str:
    m, meta = d["medium"], d["meta"]
    url = meta.get("Original URL", "")
    n = 0

    def nid():
        nonlocal n
        n += 1
        return f"b{n}"

    parts = [f'<p class="meta"><a href="index.html">All kits</a> · Article {d["num"]} · {html.escape(meta.get("Country", ""))}</p>',
             f"<h1>{html.escape(d['title'])}</h1>",
             f'<p class="meta">Original: <a href="{url}">{url}</a><br>Main keyword: {html.escape(meta.get("Main keyword", ""))}</p>']
    if meta.get("Pre-publish checks"):
        parts.append(f'<div class="note"><strong>Before publishing:</strong> {md_inline(meta["Pre-publish checks"])}</div>')

    i = nid()
    parts.append(f'<section class="card"><h2>LinkedIn post {btn(i, "plain")}</h2>'
                 f'<div class="note">Plain text for the feed. Paste as is; LinkedIn shows a preview for the link.</div>'
                 f'<pre class="plain" id="{i}">{html.escape(d["post"])}</pre></section>')

    if d["article"]:
        hi, bi = nid(), nid()
        head = (f'<div class="row"><span class="label">Headline</span><span id="{hi}">{html.escape(d["headline"])}</span> {btn(hi, "plain")}</div>'
                if d["headline"] else "")
        parts.append(f'<section class="card"><h2>{html.escape(d["article_name"])} {btn(bi, "rich", "Copy body")}</h2>{head}'
                     f'<div class="rich" id="{bi}">{md_to_html(d["article"])}</div></section>')

    rows = ""
    for key in ("Title", "Subtitle", "Tags", "Canonical URL"):
        if m.get(key):
            k = nid()
            rows += (f'<div class="row"><span class="label">{key}</span><span id="{k}">{html.escape(m[key])}</span> '
                     f'{btn(k, "plain")}</div>')
    mb = nid()
    parts.append(f'<section class="card"><h2>Medium {btn(mb, "rich", "Copy body")}</h2>{rows}'
                 f'<div class="note">Preferred: import <code>{url}</code> at medium.com/p/import (sets the canonical link). '
                 f'Otherwise paste this body into a new story and set Story settings → Advanced settings → Customize canonical link.</div>'
                 f'<div class="rich" id="{mb}">{md_to_html(medium_body)}</div></section>')

    for q, a in d["quora"]:
        qi, ai = nid(), nid()
        parts.append(f'<section class="card"><h2>Quora answer {btn(ai, "rich", "Copy answer")}</h2>'
                     f'<div class="row"><span class="label">Question</span><span id="{qi}">{html.escape(q)}</span> {btn(qi, "plain", "Copy question")}</div>'
                     f'<div class="note">Search Quora for this question (or a close existing one) and answer there; do not post the question yourself.</div>'
                     f'<div class="rich" id="{ai}">{md_to_html(a)}</div></section>')

    nav = '<nav class="pager">'
    nav += f'<a href="{prev["num"]}-{prev["slug"]}.html">← {prev["num"]}</a>' if prev else "<span></span>"
    nav += f'<a href="{nxt["num"]}-{nxt["slug"]}.html">{nxt["num"]} →</a>' if nxt else "<span></span>"
    parts.append(nav + "</nav>")
    return page(f"{d['num']} · {d['title']} — paste kit", "\n".join(parts))


def index_html(drafts: list[dict]) -> str:
    rows = "".join(
        f'<tr><td>{d["num"]}</td><td><a href="{d["num"]}-{d["slug"]}.html">{html.escape(d["title"])}</a></td>'
        f'<td>{html.escape(d["meta"].get("Country", ""))}</td><td>{len(d["quora"])}</td></tr>' for d in drafts)
    body = (f"<h1>NIKKI Advisory — paste kits</h1><p class=\"meta\">One page per article: LinkedIn post, LinkedIn article, "
            f"Medium copy and Quora answers, each with a copy button. Nothing here is published; approve each post before it goes live. "
            f"Track progress in <code>tools/backlinks/backlink-tracker.xlsx</code>.</p>"
            f'<table class="idx"><tr><th>#</th><th>Article</th><th>Country</th><th>Quora answers</th></tr>{rows}</table>')
    return page("NIKKI Advisory — paste kits", body)


def main() -> int:
    MEDIUM.mkdir(exist_ok=True)
    PASTE.mkdir(exist_ok=True)
    drafts = [parse_draft(p) for p in sorted(DRAFTS.glob("[0-9][0-9]-*.md"))]
    if not drafts:
        print("No drafts found in", DRAFTS, file=sys.stderr)
        return 1
    for i, d in enumerate(drafts):
        if not (BLOG / f"{d['slug']}.html").exists():
            print(f"  ! no article for draft {d['num']} ({d['slug']})", file=sys.stderr)
            continue
        body, notes = article_markdown(d["slug"])
        (MEDIUM / f"{d['num']}-{d['slug']}.md").write_text(medium_file(d, body, notes), encoding="utf-8")
        medium_body = f"{opening(d)}\n\n{body}\n\n---\n\n{closing(d)}"
        prev = drafts[i - 1] if i else None
        nxt = drafts[i + 1] if i + 1 < len(drafts) else None
        (PASTE / f"{d['num']}-{d['slug']}.html").write_text(kit_html(d, medium_body, prev, nxt), encoding="utf-8")
        print(f"  {d['num']} {d['slug']}: medium {len(body.split())} words, quora {len(d['quora'])}, edits {len(notes)}")
    (PASTE / "index.html").write_text(index_html(drafts), encoding="utf-8")
    print(f"Built {len(drafts)} Medium copies and paste kits.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
