#!/usr/bin/env python3
"""
arXiv Daily: builds a phone-friendly static site from today's arXiv listing.

  python build.py                         -> writes docs/index.html and docs/archive/
  python -m http.server -d docs 8000      -> preview at http://localhost:8000

On GitHub, .github/workflows/daily.yml runs this every weekday and commits docs/,
which GitHub Pages serves. LaTeX is left in place and typeset on the phone by KaTeX.

Only dependency: pylatexenc (optional; cleans up LaTeX accents/commands outside math).
Python 3.8+.
"""

import datetime as dt
import email.utils
import html
import json
import os
import re
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

# ------------------------------- CONFIG --------------------------------
# Every setting can also be overridden with an environment variable of the same name.
CATEGORIES  = os.environ.get("CATEGORIES", "astro-ph.GA")     # comma-separated, e.g. "astro-ph.GA,astro-ph.CO"
INCLUDE     = os.environ.get("INCLUDE", "new,cross")           # any of: new, cross, replace, replace-cross
FALLBACK_N  = int(os.environ.get("FALLBACK_N", "30"))          # papers to show when there is no announcement
MAX_AUTHORS = int(os.environ.get("MAX_AUTHORS", "5"))          # then "+N more", tap to expand
KEEP_DAYS   = int(os.environ.get("KEEP_DAYS", "30"))           # archive pages to keep
OUT         = Path(os.environ.get("OUT_DIR", Path(__file__).resolve().parent / "docs"))
# -----------------------------------------------------------------------

CATS = [c.strip() for c in CATEGORIES.split(",") if c.strip()]
KINDS = {k.strip() for k in INCLUDE.split(",") if k.strip()}
UA = "arxiv-daily-reader/1.0 (personal reading list)"

GROUPS = [  # (kinds, heading) in display order
    (("new",), "New submissions"),
    (("cross",), "Cross-lists"),
    (("replace", "replace-cross"), "Replacements"),
    (("recent",), "Latest submissions"),
]


# ------------------------------ fetching --------------------------------
def _get(url, tries=3):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.read()
        except Exception:
            if i == tries - 1:
                raise
            time.sleep(5 * (i + 1))


def _local(tag):
    return tag.rsplit("}", 1)[-1]


def _text(el, name):
    for c in el:
        if _local(c.tag) == name:
            return (c.text or "").strip()
    return ""


def _all(el, name):
    return [c for c in el if _local(c.tag) == name]


def _arxiv_id(s):
    m = re.search(r"(\d{4}\.\d{4,5}|[a-z\-]+(?:\.[A-Z]{2})?/\d{7})", s or "")
    return m.group(1) if m else (s or "")


def _squash(s):
    return " ".join((s or "").split())


def _split_authors(s):
    s = _squash(s)
    if not s:
        return []
    parts = [p.strip() for p in s.split(",") if p.strip()]
    if parts and " and " in parts[-1]:
        parts[-1:] = [p.strip() for p in parts[-1].split(" and ") if p.strip()]
    return parts


def fetch_rss(cat):
    """Today's announced listing for one category (empty on weekends/holidays)."""
    root = ET.fromstring(_get("https://rss.arxiv.org/rss/" + urllib.parse.quote(cat)))
    papers, listing_date = [], None
    for item in root.iter():
        if _local(item.tag) != "item":
            continue
        desc = _text(item, "description")
        kind = _text(item, "announce_type")
        if not kind:
            m = re.search(r"Announce Type:\s*([\w-]+)", desc)
            kind = m.group(1) if m else "new"
        abstract = desc.split("Abstract:", 1)[1] if "Abstract:" in desc else desc
        pub = _text(item, "pubDate")
        if pub and listing_date is None:
            try:
                listing_date = email.utils.parsedate_to_datetime(pub).date()
            except Exception:
                pass
        papers.append({
            "id": _arxiv_id(_text(item, "link") or _text(item, "guid")),
            "title": _squash(_text(item, "title")),
            "authors": _split_authors(_text(item, "creator")),
            "abstract": _squash(abstract),
            "kind": kind.lower(),
            "cats": [(c.text or "").strip() for c in _all(item, "category")],
        })
    return papers, listing_date


def fetch_api(cat, n):
    """Most recent submissions via the arXiv API (used when there is no announcement)."""
    q = urllib.parse.urlencode({
        "search_query": "cat:" + cat, "sortBy": "submittedDate",
        "sortOrder": "descending", "max_results": n,
    })
    root = ET.fromstring(_get("https://export.arxiv.org/api/query?" + q))
    papers = []
    for e in root:
        if _local(e.tag) != "entry":
            continue
        papers.append({
            "id": _arxiv_id(_text(e, "id")),
            "title": _squash(_text(e, "title")),
            "authors": [_text(a, "name") for a in _all(e, "author")],
            "abstract": _squash(_text(e, "summary")),
            "kind": "recent",
            "cats": [c.get("term", "") for c in _all(e, "category")],
            "published": _text(e, "published")[:10],
        })
    return papers


def collect():
    papers, seen, listing_date = [], set(), None
    for cat in CATS:
        items, d = fetch_rss(cat)
        listing_date = listing_date or d
        for p in items:
            if p["kind"] in KINDS and p["id"] not in seen:
                seen.add(p["id"])
                papers.append(p)
    fallback = not papers
    if fallback:
        for i, cat in enumerate(CATS):
            if i:
                time.sleep(3)  # arXiv asks for at most one API call every 3 s
            for p in fetch_api(cat, FALLBACK_N):
                if p["id"] not in seen:
                    seen.add(p["id"])
                    papers.append(p)
    date = listing_date or dt.datetime.now(dt.timezone.utc).date()
    return papers, date, fallback


# ------------------------- LaTeX -> HTML text ---------------------------
_MATH = re.compile(r"(\$\$.+?\$\$|\\\[.+?\\\]|(?<!\\)\$.+?(?<!\\)\$|\\\(.+?\\\))", re.DOTALL)
try:
    from pylatexenc.latex2text import LatexNodes2Text
    _l2t = LatexNodes2Text()
except ImportError:  # still works, just leaves e.g. \'e as-is
    _l2t = None


def _clean_text(s):
    s = s.replace("---", "\u2014").replace("--", "\u2013")
    if _l2t is not None and "\\" in s:
        try:
            s = _l2t.latex_to_text(re.sub(r"(?<!\\)%", r"\\%", s))  # '%' is a LaTeX comment
        except Exception:
            pass
    return html.escape(s, quote=False)


def tex_html(s):
    """Escape for HTML; math stays as $...$ for KaTeX, other LaTeX becomes Unicode."""
    out = []
    for seg in _MATH.split(s):
        if not seg:
            continue
        out.append(html.escape(seg, quote=False) if _MATH.fullmatch(seg) else _clean_text(seg))
    return "".join(out)


# ------------------------------ rendering -------------------------------
def _e(s):
    return html.escape(str(s), quote=True)


def render_paper(p, n):
    aid = p["id"]
    abs_url = "https://arxiv.org/abs/" + aid
    authors = [tex_html(a) for a in p["authors"]]
    shown = "; ".join(authors[:MAX_AUTHORS])
    more = ""
    if len(authors) > MAX_AUTHORS:
        rest = "; ".join(authors[MAX_AUTHORS:])
        more = ('<details><summary>+{} more</summary><span>; {}</span></details>'
                .format(len(authors) - MAX_AUTHORS, rest))
    badge = ""
    if p["kind"] == "cross":
        badge = '<span class="badge">cross-list</span>'
    elif p["kind"].startswith("replace"):
        badge = '<span class="badge">updated</span>'
    elif p.get("published"):
        badge = '<span class="badge plain">{}</span>'.format(_e(p["published"]))
    cats = " ".join('<span>{}</span>'.format(_e(c)) for c in p["cats"][:4])
    return """
<article class="paper" id="p{n}">
  <div class="idline"><span class="num">{n}</span><a href="{abs}">{aid}</a>{badge}</div>
  <h2 class="title">{title}</h2>
  <div class="authors">{shown}{more}</div>
  <div class="abstract"><p>{abstract}</p></div>
  <div class="foot"><span class="cats">{cats}</span><span class="links"><a href="{abs}">abs</a><a href="https://arxiv.org/pdf/{aid}">pdf</a><a href="https://arxiv.org/html/{aid}">html</a></span></div>
</article>""".format(n=n, abs=_e(abs_url), aid=_e(aid), badge=badge, title=tex_html(p["title"]),
                     shown=shown, more=more, abstract=tex_html(p["abstract"]), cats=cats)


def _head(title, base):
    return """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{title}</title>
<meta name="theme-color" content="#7a1f1f" media="(prefers-color-scheme: light)">
<meta name="theme-color" content="#1b1817" media="(prefers-color-scheme: dark)">
<link rel="manifest" href="{base}manifest.webmanifest">
<link rel="icon" href="{base}icons/icon-192.png">
<link rel="apple-touch-icon" href="{base}icons/apple-touch-icon.png">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-title" content="arXiv Daily">
<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/katex.min.css">
<link rel="stylesheet" href="{base}assets/app.css">
<script defer src="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/katex.min.js"></script>
<script defer src="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/contrib/auto-render.min.js"></script>
<script defer src="{base}assets/app.js"></script>
</head>
""".format(title=_e(title), base=base)


def render_day(papers, date, fallback, base):
    cats = " · ".join(CATS)
    counts = []
    short = {"New submissions": "new", "Cross-lists": "cross-list",
             "Replacements": "updated", "Latest submissions": "recent"}
    for kinds, label in GROUPS:
        k = sum(1 for p in papers if p["kind"] in kinds)
        if k:
            word = short[label] + ("s" if k != 1 and label == "Cross-lists" else "")
            counts.append("{} {}".format(k, word))
    note = ('<p class="note">No new announcement today, so these are the most recent '
            'submissions.</p>' if fallback else "")
    sections, n = [], 0
    for kinds, label in GROUPS:
        group = [p for p in papers if p["kind"] in kinds]
        if not group:
            continue
        cards = []
        for p in group:
            n += 1
            cards.append(render_paper(p, n))
        sections.append('<section class="group"><h3>{} <span>{}</span></h3>{}</section>'
                        .format(label, len(group), "".join(cards)))
    nav_archive = '<a href="{}archive/">Archive</a>'.format(base)
    body = """<body data-base="{base}">
<header class="mast">
  <div class="kicker">ARXIV DAILY</div>
  <h1>{cats}</h1>
  <p class="meta">{date} · {counts}</p>
  <hr class="rule">
  <div class="tools">
    <input id="q" type="search" placeholder="Filter…" aria-label="Filter titles, authors and abstracts">
    <button id="toggle" type="button">Titles only</button>
    {nav}
  </div>
  {note}
</header>
<main>
{sections}
<p class="empty" id="empty" hidden>No papers match that filter.</p>
</main>
<footer class="pagefoot">Data from arXiv · built {built} UTC</footer>
</body>
</html>
""".format(base=base, cats=_e(cats), date=_e(date.strftime("%A, %d %B %Y")),
           counts=_e(" · ".join(counts)), nav=nav_archive, note=note, sections="\n".join(sections),
           built=dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M"))
    title = "arXiv {} · {}".format(cats, date.strftime("%d %b %Y"))
    return _head(title, base) + body


def render_archive(index):
    rows = []
    for d in sorted(index, reverse=True):
        info = index[d]
        day = dt.date.fromisoformat(d)
        rows.append('<li><a href="{d}.html"><span>{label}</span><span class="n">{n} papers{fb}</span></a></li>'
                    .format(d=d, label=_e(day.strftime("%a %d %b %Y")), n=info["count"],
                            fb=" · recent" if info.get("fallback") else ""))
    body = """<body data-base="../">
<header class="mast">
  <div class="kicker">ARXIV DAILY</div>
  <h1>Archive</h1>
  <p class="meta">{cats} · last {keep} listings</p>
  <hr class="rule">
  <div class="tools"><a href="../">← Today</a></div>
</header>
<main><ul class="archive">{rows}</ul></main>
</body>
</html>
""".format(cats=_e(" · ".join(CATS)), keep=KEEP_DAYS, rows="".join(rows))
    return _head("arXiv Daily · Archive", "../") + body


# -------------------------------- main ----------------------------------
def main():
    papers, date, fallback = collect()
    print("{} papers for {} ({})".format(len(papers), date, "fallback" if fallback else "listing"))
    if not papers:
        print("Nothing fetched; leaving the site unchanged.")
        return

    arch = OUT / "archive"
    arch.mkdir(parents=True, exist_ok=True)
    (OUT / "index.html").write_text(render_day(papers, date, fallback, ""), encoding="utf-8")
    (arch / "{}.html".format(date.isoformat())).write_text(
        render_day(papers, date, fallback, "../"), encoding="utf-8")

    idx_file = arch / "index.json"
    try:
        index = json.loads(idx_file.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        index = {}
    index[date.isoformat()] = {"count": len(papers), "fallback": fallback}
    for old in sorted(index)[:-KEEP_DAYS] if len(index) > KEEP_DAYS else []:
        index.pop(old)
        try:
            (arch / "{}.html".format(old)).unlink()
        except OSError:
            pass
    idx_file.write_text(json.dumps(index, indent=1, sort_keys=True), encoding="utf-8")
    (arch / "index.html").write_text(render_archive(index), encoding="utf-8")
    print("Wrote", OUT / "index.html")


if __name__ == "__main__":
    main()
