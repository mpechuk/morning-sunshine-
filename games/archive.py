#!/usr/bin/env python3
"""Keep the history of the board games pages.

Run from the repository root after the day's boardgames.html is in place:

    python3 games/archive.py

It is safe to run more than once a day. It:
  1. reads the edition date from boardgames.html,
  2. saves a dated copy as games/YYYY-MM-DD.html (links adjusted for the folder),
  3. adds that day's games and mechanics to games/catalog.json,
  4. refreshes the Previous day / Next day / Catalog row on every page,
  5. rebuilds games/catalog.html,
  6. makes sure every page has its tab icon (see ICONS below),
  7. puts a copy of the top link bar (and the day row, where there is one)
     at the bottom of every page, just above the footer.

Games that already appeared on an earlier day are reported as repeats.
Only the Python standard library is used.
"""
import datetime
import html
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
GAMES = ROOT / "games"
LATEST = ROOT / "boardgames.html"
CATALOG_JSON = GAMES / "catalog.json"
CATALOG_HTML = GAMES / "catalog.html"

DAYNAV_RE = re.compile(r"\n?[ \t]*<!-- daynav -->.*?<!-- /daynav -->", re.S)
DAYNAV_CSS_RE = re.compile(r"\n?/\* daynav \*/.*?/\* /daynav \*/", re.S)
DAYNAV_CSS = """/* daynav */
nav.daynav{display:flex;flex-wrap:wrap;gap:8px 22px;padding:10px 0;border-bottom:1px solid var(--hair);font-size:13px}
nav.daynav a,nav.daynav span{font-weight:800;text-transform:uppercase;letter-spacing:.08em;text-decoration:none;padding:2px 0 1px}
nav.daynav a{color:var(--ink);border-bottom:2px solid var(--red)}
nav.daynav a:hover{color:var(--red)}
nav.daynav span.off{color:var(--muted);border-bottom:2px solid transparent}
nav.daynav .cat{margin-left:auto}
/* /daynav */"""


BOTTOMNAV_RE = re.compile(r"\n?[ \t]*<!-- bottomnav -->.*?<!-- /bottomnav -->\n?", re.S)
BOTTOMNAV_CSS_RE = re.compile(r"\n?/\* bottomnav \*/.*?/\* /bottomnav \*/", re.S)
BOTTOMNAV_CSS = """/* bottomnav */
.bottomnav{margin-top:48px;border-top:2px solid var(--rule)}
.bottomnav nav.sections{border-bottom:1px solid var(--hair,#ddd)}
.bottomnav nav:last-child{border-bottom:none}
.bottomnav + footer{margin-top:0}
/* /bottomnav */"""
ROOT_PAGES = ("index.html", "local.html", "events.html", "boardgames.html")


def set_bottomnav(page):
    """Copy the top link bar (and the daynav row right after it, if any) to
    the bottom of the page, just above the footer. Safe to run repeatedly:
    the copy is rebuilt from the top bar each time. A page that already has a
    second link bar of its own (the Good news routine writes one) is left as is."""
    page = BOTTOMNAV_RE.sub("\n", page)
    page = BOTTOMNAV_CSS_RE.sub("", page)
    if page.count('<nav class="sections"') > 1:
        return page
    i = page.find('<nav class="sections"')
    j = page.find("</nav>", i)
    if i < 0 or j < 0:
        return page
    j += len("</nav>")
    parts = [page[i:j].replace('aria-label="Sections"', 'aria-label="Sections (bottom)"')]
    hdr_end = page.find("</header>", j)
    k = page.find('<nav class="daynav"', j)
    if k >= 0 and (hdr_end < 0 or k < hdr_end):
        m = page.find("</nav>", k) + len("</nav>")
        day = page[k:m]
        day = re.sub(r'aria-label="([^"]*)"', r'aria-label="\1 (bottom)"', day, count=1)
        parts.append(day)
    block = ('<!-- bottomnav -->\n<div class="bottomnav">\n  ' + "\n  ".join(parts)
             + "\n</div>\n<!-- /bottomnav -->\n")
    f = page.find("<footer", page.find("</main>"))
    if f < 0:
        f = page.find("</main>")
        if f < 0:
            return page
        f += len("</main>\n")
    page = page[:f] + block + page[f:]
    return page.replace("</style>", BOTTOMNAV_CSS + "\n</style>", 1)


def strip_tags(s):
    return html.unescape(re.sub(r"<[^>]+>", "", s)).strip()


def edition_date(page):
    t = re.search(r'<time class="date" datetime="(\d{4}-\d{2}-\d{2})"', page)
    if t:
        return datetime.date.fromisoformat(t.group(1))
    m = re.search(r'<div class="date">([^<]+)</div>', page)
    if not m:
        sys.exit("boardgames.html has no edition date")
    return datetime.datetime.strptime(m.group(1).strip(), "%A, %B %d, %Y").date()


def pretty(d):
    return f"{d:%A}, {d:%B} {d.day}, {d.year}"


def short(d):
    return f"{d:%b} {d.day}"


def extract_games(page):
    # Newer pages: <article class="game" data-name=...> with <ul class="mechanics">.
    games = []
    for m in re.finditer(r'<article class="game" id="([^"]+)"([^>]*)>(.*?)</article>', page, re.S):
        anchor, attrs, body = m.group(1), m.group(2), m.group(3)
        dn = re.search(r'data-name="([^"]*)"', attrs)
        h2 = re.search(r"<h2[^>]*>(.*?)</h2>", body, re.S)
        name = html.unescape(dn.group(1)) if dn else (strip_tags(h2.group(1)) if h2 else anchor)
        tag = re.search(r'class="ghead".*?<span class="tag[^"]*">(.*?)</span>', body, re.S)
        typ = re.search(r"<span>Type</span>(.*?)</div>", body, re.S)
        ul = re.search(r'<ul class="mechanics"[^>]*>(.*?)</ul>', body, re.S)
        mechanics = [strip_tags(x) for x in re.findall(r"<li>(.*?)</li>", ul.group(1), re.S)] if ul else []
        games.append({
            "name": name,
            "anchor": anchor,
            "label": strip_tags(tag.group(1)) if tag else "",
            "type": strip_tags(typ.group(1)) if typ else "",
            "mechanics": [x for x in mechanics if x],
        })
    if games:
        return games
    # Older pages: <section class="game"> with a "Mechanics" list of bold labels.
    for m in re.finditer(r'<section class="game" id="([^"]+)">(.*?)</section>', page, re.S):
        anchor, body = m.group(1), m.group(2)
        h2 = re.search(r"<h2>(.*?)</h2>", body, re.S)
        name = strip_tags(re.sub(r'<span class="tag[^"]*">.*?</span>', "", h2.group(1))) if h2 else anchor
        tag = re.search(r'<h2>.*?<span class="tag[^"]*">(.*?)</span>', body, re.S)
        typ = re.search(r"<span>Type</span>(.*?)</div>", body, re.S)
        mechanics = []
        ul = re.search(r"<h3[^>]*>Mechanics</h3>\s*<ul>(.*?)</ul>", body, re.S)
        if ul:
            for li in re.findall(r"<li>(.*?)</li>", ul.group(1), re.S):
                b = re.search(r"<b>(.*?)</b>", li, re.S)
                if not b:
                    continue
                label = strip_tags(b.group(1)).rstrip(":").strip()
                rest = strip_tags(li[b.end():]).rstrip(".")
                if label.lower().startswith(("unknown", "end")):
                    continue  # not a mechanic: open questions or the end condition
                if label.lower().startswith("listed mechanics"):
                    for part in re.split(r",|\band\b", rest):
                        part = part.strip()
                        if part:
                            mechanics.append(part[0].upper() + part[1:])
                    continue
                mechanics.append(label)
        games.append({
            "name": name,
            "anchor": anchor,
            "label": strip_tags(tag.group(1)) if tag else "",
            "type": strip_tags(typ.group(1)) if typ else "",
            "mechanics": mechanics,
        })
    return games


def daynav(prev_href, next_href, prev_d, next_d, catalog_href):
    def link(href, d, word):
        if href:
            rel = "prev" if word.startswith("Previous") else "next"
            return f'<a href="{href}" rel="{rel}">{word} · {short(d)}</a>'
        return f'<span class="off" aria-disabled="true">{word}</span>'
    return ("<!-- daynav -->\n  <nav class=\"daynav\" aria-label=\"Board games by day\">"
            f"{link(prev_href, prev_d, 'Previous day')} {link(next_href, next_d, 'Next day')} "
            f'<a class="cat" href="{catalog_href}">Catalog</a></nav>\n<!-- /daynav -->')


ICON_RE = re.compile(r"\n?<!-- icon -->.*?<!-- /icon -->", re.S)
# Icon set for each page in the repository root (files in icons/, made by
# icons/make_icons.py). Dated games pages use "die", the catalog "catalog".
ICONS = {
    "index.html": "sun",
    "local.html": "pin",
    "events.html": "calendar",
    "boardgames.html": "die",
}


def icon_block(name, prefix=""):
    """Tab icon, iPhone Home Screen icon, Android manifest and theme colour."""
    i = f"{prefix}icons/{name}"
    lines = [
        f'<link rel="icon" type="image/svg+xml" href="{i}.svg">',
        f'<link rel="apple-touch-icon" sizes="180x180" href="{i}-180.png">',
        f'<link rel="manifest" href="{i}.webmanifest">',
        '<meta name="theme-color" content="#ffffff" media="(prefers-color-scheme: light)">',
        '<meta name="theme-color" content="#111111" media="(prefers-color-scheme: dark)">',
    ]
    return "<!-- icon -->\n" + "\n".join(lines) + "\n<!-- /icon -->"


def set_icon(page, name, prefix=""):
    """Put the icon links in the page head, replacing any earlier ones."""
    page = ICON_RE.sub("", page)
    return page.replace("</head>", icon_block(name, prefix) + "\n</head>", 1)


def set_daynav(page, nav):
    page = DAYNAV_RE.sub("", page)
    page = DAYNAV_CSS_RE.sub("", page)
    page = page.replace("</style>", DAYNAV_CSS + "\n</style>", 1)
    # put the row right under the section link bar
    i = page.find('<nav class="sections"')
    j = page.find("</nav>", i)
    if i < 0 or j < 0:
        sys.exit("no section link bar found")
    j += len("</nav>")
    return page[:j] + "\n  " + nav + page[j:]


def to_archive(page):
    """Adjust the latest page's relative links so it works from games/."""
    for f in ("index.html", "local.html", "events.html", "boardgames.html"):
        page = page.replace(f'href="{f}"', f'href="../{f}"')
    page = page.replace('href="./"', 'href="../"')
    page = page.replace('href="icons/', 'href="../icons/')
    # in the archive the "New board games" link goes to the newest page, not this one
    page = page.replace('href="../boardgames.html" aria-current="page"', 'href="../boardgames.html"')
    return page


def catalog_page(style, days, latest):
    by_mech = {}
    for day in days:
        for g in day["games"]:
            for mech in g["mechanics"]:
                by_mech.setdefault(mech.lower(), (mech, []))[1].append((g["name"], day))
    e = html.escape
    out = []
    for day in days:
        d = datetime.date.fromisoformat(day["date"])
        page = Path(day["page"]).name
        rows = []
        for g in day["games"]:
            mech = ", ".join(e(x) for x in g["mechanics"]) or '<span class="none">Mechanics not stated on the page</span>'
            label = f' <span class="tag alt">{e(g["label"])}</span>' if g["label"] else ""
            rows.append(f'<li><a href="{page}#{e(g["anchor"])}"><b>{e(g["name"])}</b></a>{label}'
                        f'<div class="m">{mech}</div></li>')
        out.append(f'<section class="day" id="d{day["date"]}"><h2><a href="{page}">{e(pretty(d))}</a></h2>'
                   f'<p class="cnt">{len(day["games"])} games</p><ul class="games">{"".join(rows)}</ul></section>')
    mech_rows = []
    for _, (mech, uses) in sorted(by_mech.items()):
        games = ", ".join(
            f'<a href="{Path(d["page"]).name}#{e(next(g["anchor"] for g in d["games"] if g["name"] == n))}">{e(n)}</a>'
            f' <span class="when">{short(datetime.date.fromisoformat(d["date"]))}</span>'
            for n, d in uses)
        mech_rows.append(f"<li><b>{e(mech)}</b><div class=\"m\">{games}</div></li>")
    total = sum(len(d["games"]) for d in days)
    extra_css = """
.games,.mechs{list-style:none;padding:0;margin:10px 0 0;display:grid;grid-template-columns:repeat(auto-fill,minmax(min(300px,100%),1fr));gap:0 28px}
.games li,.mechs li{border-bottom:1px solid var(--hair);padding:10px 0}
.games a,.mechs a{text-decoration:none}
.games a:hover b,.mechs a:hover{color:var(--red)}
.m{font-size:14px;color:var(--muted);margin-top:2px}
.none{font-style:italic}
.when{font-size:12px;color:var(--muted)}
section.day{margin-top:44px;border-top:10px solid var(--rule);padding-top:12px}
section.day h2 a{text-decoration:none}
.cnt{font-size:13px;color:var(--muted);margin:4px 0 0}
h2.big{margin-top:64px;border-top:10px solid var(--rule);padding-top:12px}
"""
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="light dark">
<title>Board games catalog · The Morning Sunshine</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Archivo:wght@400;500;700;800;900&display=swap" rel="stylesheet">
{icon_block("catalog", "../")}
<style>{style}{extra_css}</style>
</head>
<body>
<div class="wrap">
<header>
  <div class="masthead">
    <h1>The Morning Sunshine<span>.</span></h1>
    <div class="date">{e(pretty(latest))}</div>
  </div>
  <nav class="sections" aria-label="Sections">
    <a href="../index.html">Good news</a>
    <a href="../local.html">Henderson and Las Vegas</a>
    <a href="../events.html">Things to do</a>
    <a href="../boardgames.html">New board games</a>
  </nav>
  <nav class="daynav" aria-label="Catalog sections"><a href="#days">By day</a> <a href="#mechanics">By mechanic</a> <a class="cat" href="catalog.json">Data (JSON)</a></nav>
  <h1 class="page-title">Board games catalog<span>.</span></h1>
  <p class="opener">Every game from the daily board games page: {total} games over {len(days)} {"day" if len(days) == 1 else "days"}, newest first.</p>
  <p class="note">Mechanics are the ones each day's page names. Games whose page names none are marked.</p>
</header>
<main>
<div id="days">{"".join(out)}</div>
<h2 class="big" id="mechanics">By mechanic</h2>
<ul class="mechs">{"".join(mech_rows)}</ul>
</main>
<footer><a href="../">Back to The Morning Sunshine</a></footer>
</div>
</body>
</html>
"""


def main():
    GAMES.mkdir(exist_ok=True)
    # Tab icons on the root pages (index, local, events, boardgames).
    for page_name, icon in ICONS.items():
        path = ROOT / page_name
        if path.exists():
            page = set_bottomnav(set_icon(path.read_text(encoding="utf-8"), icon))
            path.write_text(page, encoding="utf-8")

    latest_page = LATEST.read_text(encoding="utf-8")
    d = edition_date(latest_page)
    games = extract_games(latest_page)
    if not games:
        sys.exit("no games found in boardgames.html")

    days = json.loads(CATALOG_JSON.read_text(encoding="utf-8"))["days"] if CATALOG_JSON.exists() else []
    days = [x for x in days if x["date"] != d.isoformat()]

    seen = {g["name"].casefold(): x["date"] for x in days if x["date"] < d.isoformat() for g in x["games"]}
    for g in games:
        if g["name"].casefold() in seen:
            print(f"REPEAT: {g['name']} was already on {seen[g['name'].casefold()]}")

    days.append({"date": d.isoformat(), "page": f"games/{d.isoformat()}.html", "games": games})
    days.sort(key=lambda x: x["date"], reverse=True)

    # Dated copy of today's page.
    (GAMES / f"{d.isoformat()}.html").write_text(to_archive(DAYNAV_RE.sub("", latest_page)), encoding="utf-8")

    # Refresh the day row on every dated page (oldest last in `days`).
    for i, day in enumerate(days):
        path = ROOT / day["page"]
        if not path.exists():
            continue
        newer = days[i - 1] if i > 0 else None
        older = days[i + 1] if i + 1 < len(days) else None
        nav = daynav(
            Path(older["page"]).name if older else None,
            Path(newer["page"]).name if newer else None,
            datetime.date.fromisoformat(older["date"]) if older else None,
            datetime.date.fromisoformat(newer["date"]) if newer else None,
            "catalog.html")
        page = set_icon(path.read_text(encoding="utf-8"), "die", "../")
        path.write_text(set_bottomnav(set_daynav(page, nav)), encoding="utf-8")

    # The latest page: previous day is the newest older entry, no next day.
    older = next((x for x in days if x["date"] < d.isoformat()), None)
    nav = daynav(older["page"] if older else None, None,
                 datetime.date.fromisoformat(older["date"]) if older else None, None,
                 "games/catalog.html")
    LATEST.write_text(set_bottomnav(set_daynav(latest_page, nav)), encoding="utf-8")

    CATALOG_JSON.write_text(json.dumps({"days": days}, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    style = re.search(r"<style>(.*?)</style>", LATEST.read_text(encoding="utf-8"), re.S).group(1)
    style = BOTTOMNAV_CSS_RE.sub("", style)
    CATALOG_HTML.write_text(set_bottomnav(catalog_page(style, days, datetime.date.fromisoformat(days[0]["date"]))), encoding="utf-8")

    n_mech = len({m.lower() for x in days for g in x["games"] for m in g["mechanics"]})
    print(f"{d.isoformat()}: {len(games)} games archived; catalog has {len(days)} days, {n_mech} mechanics")
    for g in games:
        if not g["mechanics"]:
            print(f"NO MECHANICS ON PAGE: {g['name']}")


if __name__ == "__main__":
    main()
