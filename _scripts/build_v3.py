#!/usr/bin/env python3
"""Build V3 "Bold": a dark, single-page portfolio at v3/.

Stdlib only. Reads _data/portfolio.json (the single source of truth) and writes
v3/index.html (main page), v3/projects/index.html (all projects, with category
filters), v3/style.css and v3/main.js. Every piece of content is HTML-escaped.
Local asset paths are emitted relative to each page ("../assets/..." on the main
page, "../../assets/..." on the projects page).

Usage (from the repo root):
    python3 -I _scripts/build_v3.py [path/to/portfolio.json] [--out v3] [--updated "November 2026"]
"""
import argparse
import html
import json
import os
import re
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_JSON = os.path.join(REPO, "_data", "portfolio.json")
DEFAULT_OUT = os.path.join(REPO, "v3")
SITE_URL = "https://maryamhonari.github.io"


def md_bold(html_text):
    """Turn **text** (already HTML-escaped) into <strong>text</strong>."""
    return re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", html_text)


def e(value):
    """HTML-escape any value (text and attribute safe)."""
    return html.escape("" if value is None else str(value), quote=True)


# Path from the page being rendered back to the repo root ("../" for v3/, "../../" for v3/projects/).
ROOT_PREFIX = "../"



_REPO_DIR = __import__("pathlib").Path(__file__).resolve().parent.parent


def _version_tag(repo_path):
    """Short content hash for local images, so browsers fetch a fresh copy when a file changes."""
    import hashlib as _h
    p = _REPO_DIR / repo_path.split("?", 1)[0].split("#", 1)[0].lstrip("/")
    if p.suffix.lower() in (".jpg", ".jpeg", ".png", ".gif", ".webp", ".svg") and p.is_file():
        return "?v=" + _h.sha1(p.read_bytes()).hexdigest()[:8]
    return ""


def href(url):
    """Return a safe href: external URLs untouched, repo-local paths made relative to the page."""
    url = (url or "").strip()
    if re.match(r"^(https?:|mailto:)", url, re.I) or url.startswith("#"):
        return url
    if re.match(r"^[a-z][a-z0-9+.-]*:", url, re.I):  # javascript:, data:, ...
        return "#"
    return ROOT_PREFIX + url.lstrip("/") + _version_tag(url)


def link(url, label, cls=""):
    c = f' class="{e(cls)}"' if cls else ""
    return f'<a{c} href="{e(href(url))}">{e(label)}</a>'


def year_of(text):
    m = re.search(r"(\d{4})", text or "")
    return int(m.group(1)) if m else 0


# Hue per tile so missing covers still get a distinct gradient (indigo/violet/teal family).
HUES = [245, 275, 175, 300, 200, 260, 160, 225, 290, 185]


def hue(i):
    return HUES[i % len(HUES)]


def one_liner(profile):
    """'across a, b and c.' in the tagline -> 'A · B · C'. Falls back to the tagline."""
    m = re.search(r"across (.+?)\.?$", profile.get("tagline") or "")
    if not m:
        return profile.get("tagline") or ""
    parts = [p.strip() for p in re.split(r",\s*|\s+and\s+", m.group(1)) if p.strip()]
    return " · ".join(p[:1].upper() + p[1:] for p in parts)


def stats(data):
    summary = (data["profile"].get("summary") or "").replace("**", "")
    out = []
    m = re.search(r"(\d+\+?)\s+years", summary)
    if m:
        out.append((m.group(1), "years of experience"))
    m = re.search(r"(\d+K\+)\s+researchers", summary)
    if m:
        out.append((m.group(1), "researchers use ML-Agents"))
    if data.get("publications"):
        out.append((str(len(data["publications"])), "publications"))
    if data.get("projects"):
        out.append((str(len(data["projects"])), "projects"))
    return out


def venue_badges(pub):
    venue = pub.get("venue") or ""
    badges = []
    for pat, label in [
        (r"PLOS ONE", "PLOS ONE"),
        (r"EMNLP", "EMNLP"),
        (r"\bBEA\b", "BEA"),
        (r"CustomNLP4U", "CustomNLP4U"),
        (r"Thesis", "M.Sc. Thesis"),
    ]:
        if re.search(pat, venue):
            badges.append(label)
    if not badges:
        badges.append(re.split(r"[,:(]", venue)[0].strip())
    return badges


# ---------------------------------------------------------------- sections

def render_links(links, cls="pill"):
    if not links:
        return ""
    items = "".join(f"<li>{link(l['url'], l['label'], cls)}</li>" for l in links)
    return f'<ul class="links" role="list">{items}</ul>'


def render_tags(tags, limit=None):
    tags = tags[:limit] if limit else tags
    if not tags:
        return ""
    return '<ul class="tags" role="list">' + "".join(f"<li>{e(t)}</li>" for t in tags) + "</ul>"


def cover_img(p, cls):
    return (
        f'<img class="{cls}" src="{e(href(p["image"]))}" alt="Cover image for {e(p["title"])}" '
        f'width="1200" height="675" loading="lazy" decoding="async" onerror="this.hidden=true">'
    )


def render_hero(data):
    p = data["profile"]
    exp0 = (data.get("experience") or [{}])[0]
    first, _, last = p["name"].partition(" ")
    role = p.get("title", "").split("|")[0].strip()
    focus = p.get("title", "").split("|")[1].strip() if "|" in p.get("title", "") else ""
    kicker = " · ".join(x for x in [role, exp0.get("org"), p.get("location")] if x)
    chips = "".join(
        f'<li class="stat"><span class="stat__num">{e(n)}</span><span class="stat__label">{e(l)}</span></li>'
        for n, l in stats(data)
    )
    socials = [
        ("GitHub", p["links"].get("github")),
        ("LinkedIn", p["links"].get("linkedin")),
        ("Scholar", p["links"].get("scholar")),
    ]
    social_html = "".join(f"<li>{link(u, l, 'ghost')}</li>" for l, u in socials if u)
    return f"""
<header class="hero" id="top">
  <div class="hero__glow" aria-hidden="true"></div>
  <div class="wrap hero__grid">
    <div class="hero__text">
      <p class="kicker"><span class="dot" aria-hidden="true"></span>{e(kicker)}</p>
      <h1 class="display"><span>{e(first)}</span> <span class="grad">{e(last)}</span></h1>
      <p class="oneliner">{e(one_liner(p))}</p>
      <p class="lead">{md_bold(e(p.get("summary")))}</p>
      <div class="hero__cta">
        <a class="btn btn--grad" href="#work">Featured work</a>
        <a class="btn" href="{e(href(p.get("cv_pdf", "")))}">Download CV</a>
        <ul class="socials" role="list">{social_html}</ul>
      </div>
      <ul class="stats" role="list" aria-label="At a glance">{chips}</ul>
    </div>
    <figure class="hero__photo">
      <div class="frame">
        <img src="{e(href(p["photo"]))}" alt="Portrait of {e(p["name"])}" width="1685" height="1920" fetchpriority="high">
      </div>
      <figcaption>{e(focus)}</figcaption>
    </figure>
  </div>
</header>"""


def render_focus(data):
    comps = "".join(f"<li>{e(c)}</li>" for c in data.get("competencies", []))
    groups = [("Languages", "languages"), ("ML", "ml"), ("Infra", "infra")]
    skills = "".join(
        f'<div class="skillset"><h3>{e(t)}</h3><p>{e(" · ".join(data["skills"].get(k, [])))}</p></div>'
        for t, k in groups if data.get("skills", {}).get(k)
    )
    return f"""
<section class="band" aria-labelledby="focus-h">
  <div class="wrap">
    <h2 id="focus-h" class="visually-hidden">Focus areas and skills</h2>
    <ul class="comps" role="list">{comps}</ul>
    <div class="skills">{skills}</div>
  </div>
</section>"""


def section_head(num, sid, title, sub=""):
    sub_html = f'<p class="section__sub">{e(sub)}</p>' if sub else ""
    return (
        f'<div class="section__head"><span class="section__num" aria-hidden="true">{e(num)}</span>'
        f'<h2 id="{sid}-h" class="section__title">{e(title)}</h2>{sub_html}</div>'
    )


def render_featured(data):
    featured = [p for p in data["projects"] if p.get("featured")]
    tiles = []
    for i, p in enumerate(featured):
        size = "xl" if i == 0 else ("md" if i < 3 else "sm")
        focusable = "" if p.get("links") else ' tabindex="0"'
        tiles.append(f"""
    <article class="tile tile--{size} reveal" style="--h:{hue(i)}"{focusable} aria-labelledby="t-{e(p['id'])}">
      {cover_img(p, "tile__img")}
      <div class="tile__body">
        <p class="meta">{e(p['org'])} <span aria-hidden="true">·</span> {e(p['period'])}</p>
        <h3 class="tile__title" id="t-{e(p['id'])}">{e(p['title'])}</h3>
        <div class="tile__more">
          <p>{e(p['blurb'])}</p>
          {render_tags(p.get('tags', []), 4)}
          {render_links(p.get('links'))}
        </div>
      </div>
    </article>""")
    return f"""
<section class="section" id="work" aria-labelledby="work-h">
  <div class="wrap">
    {section_head("01", "work", "Featured work", "Hover, focus or tap a tile for details.")}
    <div class="bento">{''.join(tiles)}
    </div>
    <p class="more-cta"><a class="btn btn--grad btn--lg" href="projects/">See all {len(data["projects"])} projects <span aria-hidden="true">→</span></a></p>
  </div>
</section>"""


CATEGORIES = [("industry", "Industry"), ("research", "Research"), ("academic", "Academic")]


def render_projects_main(data):
    """Body of v3/projects/: header, filter chips (shown only with JS) and every project."""
    projects = data["projects"]
    counts = {k: sum(1 for p in projects if p.get("category") == k) for k, _ in CATEGORIES}
    chips = [f'<button type="button" class="chip" data-filter="all" aria-pressed="true">All <span>{len(projects)}</span></button>']
    chips += [f'<button type="button" class="chip" data-filter="{e(k)}" aria-pressed="false">{e(label)} <span>{counts[k]}</span></button>'
              for k, label in CATEGORIES if counts[k]]
    summary = ", ".join(f"{counts[k]} {label.lower()}" for k, label in CATEGORIES if counts[k])
    cards = []
    for i, p in enumerate(projects):
        cat = p.get("category") or ""
        cat_label = dict(CATEGORIES).get(cat, cat.title())
        featured = '<li class="badge">Featured</li>' if p.get("featured") else ""
        more = (f'<details><summary>More</summary><p>{e(p["description"])}</p></details>'
                if p.get("description") and p.get("description") != p.get("blurb") else "")
        cards.append(f"""
      <li class="card reveal" data-category="{e(cat)}" id="{e(p['id'])}">
        <div class="card__media" style="--h:{hue(i)}">{cover_img(p, "card__img")}</div>
        <div class="card__body">
          <ul class="badges" role="list">{featured}<li class="badge badge--year">{e(cat_label)}</li></ul>
          <p class="meta">{e(p['org'])} <span aria-hidden="true">·</span> {e(p['period'])}</p>
          <h2 class="card__title">{e(p['title'])}</h2>
          <p>{e(p['blurb'])}</p>
          {render_tags(p.get('tags', []))}
          {render_links(p.get('links'), 'pill pill--sm')}
          {more}
        </div>
      </li>""")
    return f"""
<header class="pagehead" id="top">
  <div class="hero__glow" aria-hidden="true"></div>
  <div class="wrap">
    <p class="kicker"><span class="dot" aria-hidden="true"></span><span><a href="../">{e(data["profile"]["name"])}</a> / Projects</span></p>
    <h1 class="pagehead__title">All <span class="grad">projects</span></h1>
    <p class="lead">{len(projects)} projects: {e(summary)}.</p>
  </div>
</header>
<main id="main">
<section class="section section--tight" aria-label="Project list">
  <div class="wrap">
    <div class="filters" role="group" aria-label="Filter projects by category" hidden>{''.join(chips)}</div>
    <p class="filter-status" aria-live="polite"></p>
    <ul class="pgrid" role="list">{''.join(cards)}
    </ul>
  </div>
</section>
</main>"""


def render_pubs(data):
    projects = {p["id"]: p for p in data["projects"]}
    cards = []
    for pub in data.get("publications", []):
        badges = "".join(f'<li class="badge">{e(b)}</li>' for b in venue_badges(pub))
        badges += f'<li class="badge badge--year">{e(pub.get("year"))}</li>'
        authors = ""
        if pub.get("authors"):
            # Bold her name (longest variant first so "Honari-Jahromi" is not split).
            a = re.sub(r"(Maryam Honari(?:-Jahromi)?)", r"<strong>\1</strong>", e(pub["authors"]), count=1)
            authors = f'<p class="authors">{a}</p>'
        note = f'<p class="note">{e(pub["note"])}</p>' if pub.get("note") else ""
        first = (pub.get("links") or [{}])[0].get("url")
        title = link(first, pub["title"]) if first else e(pub["title"])
        if pub.get("abstract"):
            more = f'<details><summary>Abstract</summary><p>{e(pub["abstract"])}</p></details>'
        elif pub.get("project_id") in projects:
            more = (f'<details><summary>Summary</summary>'
                    f'<p>{e(projects[pub["project_id"]]["description"])}</p></details>')
        else:
            more = ""
        cards.append(f"""
      <article class="pub reveal">
        <ul class="badges" role="list">{badges}</ul>
        <h3 class="pub__title">{title}</h3>
        {authors}
        <p class="venue">{e(pub.get("venue"))}</p>
        {note}
        {render_links(pub.get("links"), "pill pill--sm")}
        {more}
      </article>""")
    return f"""
<section class="section" id="research" aria-labelledby="research-h">
  <div class="wrap">
    {section_head("02", "research", "Research & publications")}
    <div class="pubs">{''.join(cards)}
    </div>
  </div>
</section>"""


def render_journey(data):
    items = []
    for x in data.get("experience", []):
        items.append((year_of(x.get("start")), f"""
      <li class="tl__item reveal">
        <p class="tl__when"><span class="tl__type">Work</span> {e(x.get('start'))} – {e(x.get('end'))}</p>
        <h3 class="tl__org">{e(x.get('org'))}</h3>
        <p class="tl__role">{e(x.get('role'))}{(' · ' + e(x['team'])) if x.get('team') else ''} <span class="tl__loc">· {e(x.get('location'))}</span></p>
        <ul class="tl__bullets">{''.join(f'<li>{e(b)}</li>' for b in x.get('bullets', []))}</ul>
        {render_links(x.get('links'), 'pill pill--sm')}
      </li>"""))
    for x in data.get("education", []):
        school = link(x["url"], x["school"]) if x.get("url") else e(x.get("school"))
        items.append((year_of(x.get("years")), f"""
      <li class="tl__item tl__item--edu reveal">
        <p class="tl__when"><span class="tl__type">Education</span> {e(x.get('years'))}</p>
        <h3 class="tl__org">{school}</h3>
        <p class="tl__role">{e(x.get('degree'))} <span class="tl__loc">· {e(x.get('location'))}</span></p>
        <p class="tl__detail">{e(x.get('detail'))}</p>
      </li>"""))
    items.sort(key=lambda t: -t[0])  # stable: equal years keep JSON order
    return f"""
<section class="section" id="journey" aria-labelledby="journey-h">
  <div class="wrap">
    {section_head("03", "journey", "Journey")}
    <ol class="timeline" role="list">{''.join(h for _, h in items)}
    </ol>
  </div>
</section>"""


def render_honors(data):
    rows = []
    for h in data.get("talks_honors", []):
        text = link(h["url"], h["text"]) if h.get("url") else e(h["text"])
        rows.append(f'<li class="honor reveal"><span class="honor__year">{e(h["year"])}</span>'
                    f'<span class="honor__text">{text}</span></li>')
    return f"""
<section class="section" id="honors" aria-labelledby="honors-h">
  <div class="wrap">
    {section_head("04", "honors", "Talks & honors")}
    <ul class="honors" role="list">{''.join(rows)}</ul>
  </div>
</section>"""


def render_footer(data, updated):
    p = data["profile"]
    L = p.get("links", {})
    buttons = [
        ("GitHub", L.get("github")),
        ("LinkedIn", L.get("linkedin")),
        ("Google Scholar", L.get("scholar")),
        ("Twitter", L.get("twitter")),
        ("CV (PDF)", p.get("cv_pdf")),
    ]
    btns = "".join(f"<li>{link(u, l, 'btn')}</li>" for l, u in buttons if u)
    return f"""
<footer class="contact" id="contact" aria-labelledby="contact-h">
  <div class="contact__glow" aria-hidden="true"></div>
  <div class="wrap">
    <p class="kicker"><span class="dot" aria-hidden="true"></span>Contact</p>
    <h2 id="contact-h" class="contact__title">Let’s <span class="grad">connect.</span></h2>
    <p class="contact__email"><span class="visually-hidden">Email (obfuscated): </span><code>{e(p.get('email_obfuscated'))}</code></p>
    <ul class="contact__links" role="list">{btns}</ul>
    <p class="fineprint">© {e(p['name'])} · {e(p.get('location'))} · Last updated {e(updated)}</p>
  </div>
</footer>"""


FAVICON = ("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'%3E"
           "%3Cdefs%3E%3ClinearGradient id='g' x1='0' y1='0' x2='1' y2='1'%3E%3Cstop offset='0' "
           "stop-color='%238b93ff'/%3E%3Cstop offset='1' stop-color='%232dd4bf'/%3E%3C/linearGradient%3E"
           "%3C/defs%3E%3Crect width='64' height='64' rx='16' fill='url(%23g)'/%3E%3C/svg%3E")


def render_shell(data, updated, *, title, desc, path, body, home, projects, anchors, switcher, extra_head=""):
    """Common page frame. `home`/`projects` are links to the two pages, `anchors` the prefix for
    main-page section links ("#" on the main page, "../#" on the projects page)."""
    p = data["profile"]
    url = f"{SITE_URL}/{path}"
    og_image = SITE_URL + "/" + p["photo"].lstrip("/")
    on_projects = projects == "./"
    nav = [(f"{anchors}work", "Work", False), (projects, "Projects", on_projects),
           (f"{anchors}research", "Research", False), (f"{anchors}journey", "Journey", False),
           (f"{anchors}honors", "Honors", False)]
    current = ' class="is-active" aria-current="page"'
    nav_html = "".join(f'<li><a href="{e(h)}"{current if cur else ""}>{e(t)}</a></li>' for h, t, cur in nav)
    initials = "".join(w[0] for w in p["name"].split()[:2])
    v1, v2, v3 = switcher
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<meta name="author" content="{e(p['name'])}">
<meta name="theme-color" content="#0b0f1a">
<meta name="color-scheme" content="dark">
<link rel="canonical" href="{e(url)}">
<meta property="og:type" content="website">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{e(url)}">
<meta property="og:image" content="{e(og_image)}">
<meta property="og:image:alt" content="Portrait of {e(p['name'])}">
<meta name="twitter:card" content="summary">
<meta name="twitter:title" content="{e(title)}">
<meta name="twitter:description" content="{e(desc)}">
<meta name="twitter:image" content="{e(og_image)}">
<link rel="icon" href="{FAVICON}">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&amp;family=Space+Grotesk:wght@500;600;700&amp;display=swap">
<link rel="stylesheet" href="{home}style.css">
{extra_head}<script src="{home}main.js" defer></script>
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
<nav class="topnav" aria-label="Primary">
  <div class="wrap topnav__inner">
    <a class="brand" href="{e(home)}" aria-label="{e(p['name'])}, home">{e(initials)}</a>
    <ul class="topnav__links" role="list">{nav_html}</ul>
    <a class="btn btn--sm btn--grad" href="#contact">Contact</a>
  </div>
</nav>
{body}
{render_footer(data, updated)}
<!-- remove after review -->
<nav id="review-switcher" aria-label="Design versions for review">
  <a href="{v1}">V1</a><a href="{v2}">V2</a><a href="{v3}" aria-current="page">V3</a>
</nav>
</body>
</html>
"""


def render_page(data, updated):
    global ROOT_PREFIX
    ROOT_PREFIX = "../"
    p = data["profile"]
    ld = {
        "@context": "https://schema.org",
        "@type": "Person",
        "name": p["name"],
        "jobTitle": p.get("title", "").split("|")[0].strip(),
        "worksFor": {"@type": "Organization", "name": (data.get("experience") or [{}])[0].get("org")},
        "address": p.get("location"),
        "image": SITE_URL + "/" + p["photo"].lstrip("/"),
        "url": SITE_URL + "/",
        "sameAs": [u for u in p.get("links", {}).values() if u],
    }
    ld_json = json.dumps(ld, ensure_ascii=False).replace("</", "<\\/")
    body = f"""{render_hero(data)}
<main id="main">
{render_focus(data)}
{render_featured(data)}
{render_pubs(data)}
{render_journey(data)}
{render_honors(data)}
</main>"""
    return render_shell(
        data, updated,
        title=f'{p["name"]} — {p.get("title", "").replace("|", "·")}',
        desc=p.get("tagline") or "", path="v3/", body=body,
        home="./", projects="projects/", anchors="#", switcher=("../", "../v2/", "./"),
        extra_head=f'<script type="application/ld+json">{ld_json}</script>\n')


def render_projects_page(data, updated):
    global ROOT_PREFIX
    ROOT_PREFIX = "../../"
    p = data["profile"]
    n = len(data["projects"])
    return render_shell(
        data, updated,
        title=f'Projects · {p["name"]}',
        desc=f'All {n} projects by {p["name"]}, across industry, research and academic work.',
        path="v3/projects/", body=render_projects_main(data),
        home="../", projects="./", anchors="../#", switcher=("../../", "../../v2/", "../"))


# ---------------------------------------------------------------- assets

CSS = r"""/* V3 "Bold" — generated by _scripts/build_v3.py. Edit the generator, not this file. */
:root{
  --bg:#0b0f1a; --bg2:#111727; --card:#141b2e; --line:rgba(255,255,255,.09);
  --text:#eef0f8; --muted:#a8afc9; --dim:#8b93b0;
  --indigo:#8b93ff; --violet:#c084fc; --teal:#2dd4bf; --teal-l:#5eead4;
  --grad:linear-gradient(100deg,var(--indigo) 0%,var(--violet) 48%,var(--teal) 100%);
  --display:"Space Grotesk","Inter Tight","Inter",system-ui,-apple-system,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;
  --body:"Inter",system-ui,-apple-system,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;
  --mono:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;
  --r:22px; --wrap:1200px;
}
*,*::before,*::after{box-sizing:border-box}
[hidden]{display:none!important}
html{scroll-behavior:smooth;-webkit-text-size-adjust:100%}
body{margin:0;background:var(--bg);color:var(--text);font:400 1rem/1.65 var(--body);
  -webkit-font-smoothing:antialiased;overflow-x:hidden}
img{max-width:100%;display:block}
a{color:var(--teal-l);text-underline-offset:.2em;text-decoration-thickness:1px}
a:hover{color:#99f6e4}
:focus-visible{outline:3px solid var(--teal-l);outline-offset:3px;border-radius:6px}
h1,h2,h3{font-family:var(--display);line-height:1.1;margin:0;letter-spacing:-.02em}
p{margin:0}
ul,ol{margin:0;padding:0}
ul[role=list],ol[role=list]{list-style:none}
code{font-family:var(--mono)}
.wrap{max-width:var(--wrap);margin:0 auto;padding:0 clamp(1.1rem,4vw,2rem)}
.visually-hidden{position:absolute!important;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}
.skip{position:absolute;left:1rem;top:-4rem;z-index:100;background:var(--teal-l);color:#06201c;padding:.6rem 1rem;border-radius:10px;font-weight:600}
.skip:focus{top:1rem}
.grad{background:var(--grad);-webkit-background-clip:text;background-clip:text;color:transparent}

/* ---------- buttons, pills, tags ---------- */
.btn{display:inline-flex;align-items:center;gap:.5rem;padding:.75rem 1.25rem;border-radius:999px;
  border:1px solid rgba(255,255,255,.18);color:var(--text);text-decoration:none;font-weight:600;
  background:rgba(255,255,255,.04);transition:background .2s,border-color .2s,transform .2s}
.btn:hover{background:rgba(255,255,255,.1);border-color:rgba(255,255,255,.35);color:var(--text)}
.btn--grad{background:var(--grad);color:#0b0f1a;border-color:transparent}
.btn--grad:hover{color:#0b0f1a;filter:brightness(1.08);background:var(--grad)}
.btn--sm{padding:.45rem .95rem;font-size:.9rem}
.ghost{color:var(--muted);text-decoration:none;font-weight:500;padding:.4rem .2rem;border-bottom:1px solid transparent}
.ghost:hover{color:var(--text);border-bottom-color:var(--teal)}
.links{display:flex;flex-wrap:wrap;gap:.5rem;margin-top:1rem}
.pill{display:inline-block;padding:.4rem .85rem;border-radius:999px;font-size:.88rem;font-weight:500;
  color:var(--text);text-decoration:none;background:rgba(255,255,255,.08);border:1px solid rgba(255,255,255,.16)}
.pill::after{content:" \2197";color:var(--teal-l)}
.pill:hover{background:rgba(94,234,212,.14);border-color:var(--teal);color:#fff}
.pill--sm{font-size:.82rem;padding:.3rem .75rem}
.tags{display:flex;flex-wrap:wrap;gap:.35rem;margin-top:.8rem}
.tags li{font-size:.75rem;letter-spacing:.02em;color:#d6dbf0;padding:.15rem .55rem;border-radius:6px;background:rgba(255,255,255,.08)}
.meta{font-size:.8rem;letter-spacing:.06em;text-transform:uppercase;color:var(--muted);font-weight:600}
.kicker{display:inline-flex;align-items:center;gap:.6rem;font-size:.85rem;letter-spacing:.08em;text-transform:uppercase;color:var(--muted);font-weight:600}
.dot{width:.55rem;height:.55rem;border-radius:50%;background:var(--teal);box-shadow:0 0 0 4px rgba(45,212,191,.18)}

/* ---------- top nav ---------- */
.topnav{position:sticky;top:0;z-index:50;background:rgba(11,15,26,.72);backdrop-filter:blur(14px);-webkit-backdrop-filter:blur(14px);border-bottom:1px solid var(--line)}
.topnav__inner{display:flex;align-items:center;gap:1.5rem;height:64px}
.brand{font-family:var(--display);font-weight:700;font-size:1.05rem;text-decoration:none;color:#0b0f1a;
  background:var(--grad);width:40px;height:40px;border-radius:12px;display:grid;place-items:center}
.brand:hover{color:#0b0f1a}
.topnav__links{display:flex;gap:1.6rem;margin-left:auto}
.topnav__links a{color:var(--muted);text-decoration:none;font-weight:500;font-size:.95rem}
.topnav__links a:hover,.topnav__links a.is-active{color:var(--text)}

/* ---------- hero ---------- */
.hero{position:relative;overflow:hidden;padding:clamp(3rem,8vw,6.5rem) 0 clamp(3rem,6vw,5rem);isolation:isolate}
.hero__glow,.contact__glow{position:absolute;inset:-20% -10% auto -10%;height:140%;z-index:-1;pointer-events:none}
.hero__glow::before,.hero__glow::after,.contact__glow::before{content:"";position:absolute;border-radius:50%;filter:blur(90px);opacity:.55}
.hero__glow::before{width:46vw;height:46vw;left:-6vw;top:2%;background:radial-gradient(circle,#5b5bf0 0%,transparent 65%);animation:drift 18s ease-in-out infinite alternate}
.hero__glow::after{width:40vw;height:40vw;right:-4vw;top:18%;background:radial-gradient(circle,#0fb5a3 0%,transparent 65%);animation:drift 22s ease-in-out infinite alternate-reverse}
.hero::after{content:"";position:absolute;inset:0;z-index:-1;pointer-events:none;
  background-image:linear-gradient(rgba(255,255,255,.035) 1px,transparent 1px),linear-gradient(90deg,rgba(255,255,255,.035) 1px,transparent 1px);
  background-size:56px 56px;-webkit-mask-image:radial-gradient(ellipse at 50% 30%,#000 20%,transparent 75%);mask-image:radial-gradient(ellipse at 50% 30%,#000 20%,transparent 75%)}
@keyframes drift{0%{transform:translate(0,0) scale(1)}50%{transform:translate(6vw,4vh) scale(1.12)}100%{transform:translate(-3vw,8vh) scale(.95)}}
.hero__grid{display:grid;grid-template-columns:minmax(0,1.45fr) minmax(0,1fr);gap:clamp(2rem,5vw,4.5rem);align-items:center}
.display{font-size:clamp(3.6rem,10.5vw,8.6rem);font-weight:700;line-height:.92;letter-spacing:-.045em;margin:1.1rem 0 1.4rem}
.display span{display:block}
.oneliner{font-family:var(--display);font-size:clamp(1.15rem,2.1vw,1.6rem);font-weight:500;color:var(--text);margin-bottom:1.1rem}
.lead{color:var(--muted);font-size:1.05rem;max-width:62ch}
.lead strong{color:var(--text);font-weight:600}
.hero__cta{display:flex;flex-wrap:wrap;align-items:center;gap:.8rem 1rem;margin-top:1.8rem}
.socials{display:flex;gap:1rem;margin-left:.4rem}
.stats{display:flex;flex-wrap:wrap;gap:.7rem;margin-top:2.2rem}
.stat{display:flex;align-items:baseline;gap:.5rem;padding:.6rem 1rem;border-radius:14px;background:rgba(255,255,255,.05);border:1px solid var(--line)}
.stat__num{font-family:var(--display);font-weight:700;font-size:1.45rem;background:var(--grad);-webkit-background-clip:text;background-clip:text;color:transparent}
.stat__label{color:var(--muted);font-size:.88rem}
.hero__photo{margin:0;justify-self:center;width:min(100%,420px)}
.frame{position:relative;border-radius:36px;padding:6px;background:var(--grad);transform:rotate(2.5deg);
  box-shadow:0 30px 80px -20px rgba(139,147,255,.45),0 0 0 1px rgba(255,255,255,.06)}
.frame::before{content:"";position:absolute;inset:-14px;border-radius:44px;border:1px dashed rgba(255,255,255,.18);transform:rotate(-5deg);pointer-events:none}
.frame img{border-radius:30px;aspect-ratio:4/5;width:100%;height:auto;object-fit:cover;object-position:50% 30%}
.hero__photo figcaption{margin-top:1.6rem;text-align:center;font-size:.85rem;letter-spacing:.06em;text-transform:uppercase;color:var(--muted)}

/* ---------- focus band ---------- */
.band{border-block:1px solid var(--line);background:linear-gradient(180deg,rgba(255,255,255,.02),transparent);padding:2rem 0}
.comps{display:flex;flex-wrap:wrap;gap:.6rem}
.comps li{font-family:var(--display);font-weight:500;font-size:1rem;padding:.5rem 1rem;border-radius:999px;border:1px solid rgba(139,147,255,.35);background:rgba(139,147,255,.08)}
.skills{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:1.2rem;margin-top:1.4rem}
.skillset h3{font-size:.78rem;letter-spacing:.1em;text-transform:uppercase;color:var(--teal-l);font-family:var(--body);font-weight:600;margin-bottom:.25rem}
.skillset p{color:var(--muted);font-size:.95rem}

/* ---------- sections ---------- */
.section{padding:clamp(4rem,9vw,7rem) 0 0}
.section__head{display:grid;grid-template-columns:auto 1fr;align-items:end;column-gap:1.2rem;margin-bottom:2.2rem}
.section__num{font-family:var(--display);font-weight:700;font-size:clamp(2.6rem,6vw,4.4rem);line-height:.9;background:var(--grad);-webkit-background-clip:text;background-clip:text;color:transparent;opacity:.9}
.section__title{font-size:clamp(2rem,5vw,3.6rem);font-weight:700;letter-spacing:-.035em}
.section__sub{grid-column:2;color:var(--muted);margin-top:.4rem}

/* ---------- bento ---------- */
.bento{display:grid;grid-template-columns:repeat(12,minmax(0,1fr));grid-auto-rows:290px;gap:1rem;grid-auto-flow:dense}
.tile{position:relative;overflow:hidden;border-radius:var(--r);isolation:isolate;border:1px solid var(--line);
  background:radial-gradient(120% 120% at 0% 0%,hsl(var(--h) 85% 62% / .55),transparent 55%),
    radial-gradient(90% 90% at 100% 100%,hsl(calc(var(--h) + 70) 80% 50% / .4),transparent 60%),
    linear-gradient(135deg,hsl(var(--h) 55% 20%),hsl(calc(var(--h) + 40) 50% 12%))}
.tile--xl{grid-column:span 7;grid-row:span 2}
.tile--md{grid-column:span 5}
.tile--sm{grid-column:span 4}
.tile__img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;z-index:-2;transition:transform .6s cubic-bezier(.2,.7,.2,1)}
.tile::after{content:"";position:absolute;inset:0;z-index:-1;
  background:linear-gradient(to top,rgba(8,11,20,.96) 0%,rgba(8,11,20,.78) 38%,rgba(8,11,20,.25) 70%,rgba(8,11,20,.05) 100%)}
.tile__body{position:absolute;left:0;right:0;bottom:0;padding:1.4rem 1.5rem}
.tile__title{font-size:1.4rem;font-weight:600;margin-top:.35rem;text-shadow:0 1px 12px rgba(0,0,0,.5)}
.tile--xl .tile__title{font-size:clamp(1.7rem,2.6vw,2.4rem);max-width:20ch}
.tile--xl .tile__body{padding:2rem}
.tile__more>p{color:#dfe3f3;margin-top:.7rem;font-size:.95rem}
.tile .meta{color:#c9cfe6}
@media (hover:hover) and (min-width:641px){
  .tile__more{max-height:0;opacity:0;overflow:hidden;transition:max-height .45s ease,opacity .3s ease}
  .tile:hover .tile__more,.tile:focus-within .tile__more,.tile:focus .tile__more{max-height:20rem;opacity:1}
  .tile:hover .tile__img,.tile:focus-within .tile__img{transform:scale(1.05)}
  .tile:hover,.tile:focus-within{border-color:rgba(139,147,255,.5)}
}

/* ---------- more projects ---------- */
.more-cta{display:flex;justify-content:center;margin-top:2rem}
.btn--lg{padding:1rem 2rem;font-size:1.1rem;font-family:var(--display);box-shadow:0 18px 50px -18px rgba(139,147,255,.7)}
.btn--lg span{transition:transform .2s}
.btn--lg:hover span{transform:translateX(4px)}

/* ---------- projects page ---------- */
.pagehead{position:relative;overflow:hidden;isolation:isolate;padding:clamp(3rem,7vw,5.5rem) 0 1rem}
.pagehead .kicker a{color:inherit;text-decoration:none}
.pagehead .kicker a:hover{color:var(--text);text-decoration:underline}
.pagehead__title{font-size:clamp(3.2rem,9vw,7rem);font-weight:700;letter-spacing:-.045em;line-height:.95;margin:1rem 0 1.2rem}
.section--tight{padding-top:2rem}
.filters{display:flex;flex-wrap:wrap;gap:.6rem;margin-bottom:.8rem}
.chip{font:600 .95rem var(--body);color:var(--muted);background:rgba(255,255,255,.05);border:1px solid rgba(255,255,255,.18);
  padding:.55rem 1.1rem;border-radius:999px;cursor:pointer;transition:background .2s,color .2s,border-color .2s}
.chip span{font-weight:500;opacity:.8;margin-left:.2rem}
.chip:hover{color:var(--text);border-color:rgba(255,255,255,.35)}
.chip[aria-pressed=true]{background:var(--grad);color:#0b0f1a;border-color:transparent}
.filter-status{color:var(--muted);font-size:.9rem;min-height:1.4em;margin-bottom:1.2rem}
.pgrid{display:grid;grid-template-columns:repeat(auto-fill,minmax(320px,1fr));gap:1.1rem}
.pgrid .card__title{font-size:1.25rem}
.pgrid .badges{margin-bottom:.2rem}
.card details{margin-top:.6rem}
.card{display:flex;flex-direction:column;border-radius:18px;overflow:hidden;background:var(--card);border:1px solid var(--line);transition:border-color .2s,transform .2s}
.card:hover{border-color:rgba(94,234,212,.4)}
.card__media{aspect-ratio:16/9;
  background:radial-gradient(100% 120% at 0% 0%,hsl(var(--h) 85% 60% / .5),transparent 60%),linear-gradient(135deg,hsl(var(--h) 50% 22%),hsl(calc(var(--h) + 50) 50% 13%))}
.card__img{width:100%;height:100%;object-fit:cover}
.tile__img,.card__img{color:transparent;font-size:0} /* hide alt text of a missing cover if JS (onerror) is off */
.card__body{padding:1.1rem 1.2rem 1.3rem;display:flex;flex-direction:column;gap:.45rem}
.card__title{font-size:1.15rem;font-weight:600}
.card__body>p:not(.meta){color:var(--muted);font-size:.93rem}
.card .meta{font-size:.72rem}
.card .links{margin-top:auto;padding-top:.5rem}

/* ---------- publications ---------- */
.pubs{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:1rem}
.pub{position:relative;padding:1.6rem;border-radius:var(--r);background:var(--card);border:1px solid var(--line);overflow:hidden}
.pub::before{content:"";position:absolute;inset:0 0 auto 0;height:3px;background:var(--grad)}
.badges{display:flex;flex-wrap:wrap;gap:.4rem;margin-bottom:.9rem}
.badge{font-size:.72rem;font-weight:700;letter-spacing:.06em;text-transform:uppercase;padding:.25rem .6rem;border-radius:6px;color:#0b0f1a;background:var(--grad)}
.badge--year{background:transparent;color:var(--text);border:1px solid rgba(255,255,255,.25)}
.pub__title{font-size:1.25rem;font-weight:600;line-height:1.25}
.pub__title a{color:var(--text);text-decoration:none;background-image:linear-gradient(var(--teal),var(--teal));background-size:0 2px;background-repeat:no-repeat;background-position:0 100%;transition:background-size .3s}
.pub__title a:hover{background-size:100% 2px}
.authors{margin-top:.6rem;color:var(--muted);font-size:.92rem}
.authors strong{color:var(--text);font-weight:600}
.venue{margin-top:.35rem;font-style:italic;color:#cfd4ea;font-size:.92rem}
.note{margin-top:.35rem;color:var(--teal-l);font-size:.88rem}
details{margin-top:1rem;border-top:1px solid var(--line);padding-top:.8rem}
summary{cursor:pointer;font-weight:600;color:var(--text);list-style:none;display:inline-flex;align-items:center;gap:.5rem}
summary::-webkit-details-marker{display:none}
summary::before{content:"+";display:grid;place-items:center;width:1.4rem;height:1.4rem;border-radius:50%;border:1px solid rgba(255,255,255,.3);font-size:.95rem;line-height:1}
details[open] summary::before{content:"\2212"}
details p{margin-top:.7rem;color:var(--muted);font-size:.93rem}

/* ---------- timeline ---------- */
.timeline{position:relative;padding-left:2.2rem;max-width:880px}
.timeline::before{content:"";position:absolute;left:.45rem;top:.4rem;bottom:.4rem;width:2px;background:linear-gradient(180deg,var(--indigo),var(--violet),var(--teal));border-radius:2px}
.tl__item{position:relative;padding-bottom:2.4rem}
.tl__item::before{content:"";position:absolute;left:-2.2rem;top:.35rem;width:1rem;height:1rem;border-radius:50%;background:var(--bg);border:3px solid var(--indigo);box-shadow:0 0 0 5px rgba(139,147,255,.15)}
.tl__item--edu::before{border-color:var(--teal);box-shadow:0 0 0 5px rgba(45,212,191,.15)}
.tl__when{font-size:.85rem;color:var(--muted);font-weight:500;display:flex;align-items:center;gap:.6rem;flex-wrap:wrap}
.tl__type{font-size:.68rem;font-weight:700;letter-spacing:.1em;text-transform:uppercase;padding:.15rem .5rem;border-radius:5px;background:rgba(139,147,255,.16);color:#c7cbff}
.tl__item--edu .tl__type{background:rgba(45,212,191,.14);color:var(--teal-l)}
.tl__org{font-size:clamp(1.6rem,3.2vw,2.3rem);font-weight:700;margin-top:.35rem;letter-spacing:-.03em}
.tl__org a{color:var(--text);text-decoration:none}
.tl__org a:hover{color:var(--teal-l)}
.tl__role{font-weight:500;margin-top:.25rem}
.tl__loc{color:var(--dim);font-weight:400}
.tl__bullets{margin-top:.6rem;padding-left:1.1rem;color:var(--muted)}
.tl__bullets li{margin-top:.25rem}
.tl__bullets li::marker{color:var(--violet)}
.tl__detail{margin-top:.5rem;color:var(--muted)}

/* ---------- honors ---------- */
.honors{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:.8rem}
.honor{display:grid;grid-template-columns:5.5rem 1fr;gap:1rem;align-items:baseline;padding:1.1rem 1.3rem;border-radius:16px;background:var(--card);border:1px solid var(--line)}
.honor__year{font-family:var(--display);font-weight:700;font-size:1.15rem;background:var(--grad);-webkit-background-clip:text;background-clip:text;color:transparent}
.honor__text{color:#dde1f2}

/* ---------- contact ---------- */
.contact{position:relative;overflow:hidden;isolation:isolate;margin-top:clamp(5rem,10vw,8rem);padding:clamp(4rem,9vw,7rem) 0 6.5rem;border-top:1px solid var(--line)}
.contact__glow{inset:auto -10% -40% -10%;height:120%}
.contact__glow::before{width:70vw;height:40vw;left:15vw;bottom:-5vw;background:radial-gradient(ellipse,#6d4ef0 0%,#0fb5a3 45%,transparent 70%);opacity:.4}
.contact__title{font-size:clamp(3.2rem,11vw,9rem);font-weight:700;letter-spacing:-.05em;line-height:.95;margin:1rem 0 1.6rem}
.contact__email code{font-size:clamp(1rem,2.2vw,1.35rem);color:var(--text);background:rgba(255,255,255,.06);border:1px solid var(--line);padding:.5rem .9rem;border-radius:10px;display:inline-block}
.contact__links{display:flex;flex-wrap:wrap;gap:.7rem;margin-top:2rem}
.fineprint{margin-top:3rem;color:var(--dim);font-size:.85rem}

/* ---------- review switcher (remove after review) ---------- */
#review-switcher{position:fixed;right:1rem;bottom:1rem;z-index:90;display:flex;gap:.2rem;padding:.3rem;border-radius:999px;
  background:rgba(17,23,39,.9);border:1px solid rgba(255,255,255,.18);backdrop-filter:blur(10px);-webkit-backdrop-filter:blur(10px);box-shadow:0 10px 30px rgba(0,0,0,.4)}
#review-switcher a{padding:.35rem .8rem;border-radius:999px;color:var(--muted);text-decoration:none;font-weight:600;font-size:.85rem}
#review-switcher a:hover{color:var(--text)}
#review-switcher a[aria-current]{background:var(--grad);color:#0b0f1a}

/* ---------- scroll reveal (JS adds .reveal--pending only to below-the-fold items) ---------- */
@media (prefers-reduced-motion:no-preference){
  .reveal--pending{opacity:0;transform:translateY(24px)}
  .reveal--in{opacity:1;transform:none;transition:opacity .7s ease,transform .7s cubic-bezier(.2,.7,.2,1)}
}
@media (prefers-reduced-motion:reduce){
  html{scroll-behavior:auto}
  *,*::before,*::after{animation:none!important;transition:none!important}
}

/* ---------- responsive ---------- */
@media (max-width:1000px){
  .hero__grid{grid-template-columns:1fr}
  .hero__photo{order:-1;width:min(70%,320px)}
  .bento{grid-template-columns:repeat(2,minmax(0,1fr));grid-auto-rows:300px}
  .tile--xl{grid-column:span 2;grid-row:span 1}
  .tile--md,.tile--sm{grid-column:span 1}
  .pubs,.honors{grid-template-columns:1fr}
  .topnav__links{gap:1.1rem}
}
@media (max-width:760px){
  .topnav__links{display:none}
  .topnav__inner{justify-content:space-between}
  .skills{grid-template-columns:1fr}
}
@media (max-width:640px){
  .bento{grid-template-columns:1fr;grid-auto-rows:auto}
  .tile--xl,.tile--md,.tile--sm{grid-column:auto;grid-row:auto}
  /* Stacked tiles on phones: cover on top (16:9), text on an opaque dark panel below. */
  .tile{display:block;min-height:0}
  .tile::after{display:none}
  .tile__img{position:relative;inset:auto;height:auto;aspect-ratio:16/9;z-index:auto}
  .tile__img[hidden]{display:block!important;visibility:hidden} /* keep the 16:9 slot so the gradient fallback shows */
  .tile__body,.tile--xl .tile__body{position:relative;padding:1.2rem 1.3rem 1.4rem;background:var(--card);border-top:1px solid var(--line)}
  .tile__title,.tile--xl .tile__title{font-size:1.4rem;text-shadow:none}
  #review-switcher{right:.6rem;bottom:.6rem;padding:.2rem;opacity:.55;transition:opacity .2s}
  #review-switcher:hover,#review-switcher:focus-within{opacity:1}
  #review-switcher a{padding:.22rem .55rem;font-size:.72rem}
  .pgrid{grid-template-columns:1fr}
  .btn--lg{width:100%;justify-content:center}
  .section__head{grid-template-columns:1fr}
  .section__sub{grid-column:1}
  .honor{grid-template-columns:1fr;gap:.2rem}
  .hero__cta .btn{flex:1 1 auto;justify-content:center}
  .socials{margin-left:0;width:100%}
  .display{font-size:clamp(3.4rem,17vw,5rem)}
  .frame img{aspect-ratio:1/1}
}
@media print{
  .topnav,#review-switcher,.hero__glow,.contact__glow{display:none}
  .reveal--pending{opacity:1;transform:none}
  .tile__more{max-height:none!important;opacity:1!important}
}
"""

JS = r"""/* V3 "Bold" — generated by _scripts/build_v3.py. Progressive enhancement only:
   the page is fully readable without this script. */
(function () {
  "use strict";
  var reduce = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  // Scroll reveal: only items that start below the fold get hidden, so nothing visible
  // ever flashes. Skipped under reduced motion, without IntersectionObserver, and in
  // automated browsers (so full-page screenshots show everything).
  if (!reduce && "IntersectionObserver" in window && !navigator.webdriver) {
    var vh = window.innerHeight || document.documentElement.clientHeight;
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) {
        if (en.isIntersecting) {
          en.target.classList.add("reveal--in");
          en.target.classList.remove("reveal--pending");
          io.unobserve(en.target);
        }
      });
    }, { rootMargin: "0px 0px -8% 0px", threshold: 0.08 });
    document.querySelectorAll(".reveal").forEach(function (el) {
      if (el.getBoundingClientRect().top > vh) {
        el.classList.add("reveal--pending");
        io.observe(el);
      }
    });
  }

  // Highlight the current section in the top nav.
  if ("IntersectionObserver" in window) {
    var links = {};
    document.querySelectorAll('.topnav__links a[href^="#"]').forEach(function (a) {
      links[a.getAttribute("href").slice(1)] = a;
    });
    var spy = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) {
        var a = links[en.target.id];
        if (!a) return;
        if (en.isIntersecting) {
          Object.keys(links).forEach(function (k) {
            links[k].classList.remove("is-active");
            links[k].removeAttribute("aria-current");
          });
          a.classList.add("is-active");
          a.setAttribute("aria-current", "true");
        }
      });
    }, { rootMargin: "-45% 0px -50% 0px" });
    Object.keys(links).forEach(function (id) {
      var s = document.getElementById(id);
      if (s) spy.observe(s);
    });
  }

  // Projects page: category filter chips. The chips are rendered `hidden` and only shown
  // here, so without JS every project is listed and no dead controls appear.
  var bar = document.querySelector(".filters");
  if (bar) {
    var cards = document.querySelectorAll(".pgrid > .card");
    var status = document.querySelector(".filter-status");
    var chips = bar.querySelectorAll(".chip");
    bar.hidden = false;
    bar.addEventListener("click", function (ev) {
      var chip = ev.target.closest(".chip");
      if (!chip) return;
      var f = chip.getAttribute("data-filter");
      chips.forEach(function (c) { c.setAttribute("aria-pressed", String(c === chip)); });
      var shown = 0;
      cards.forEach(function (card) {
        var match = f === "all" || card.getAttribute("data-category") === f;
        card.hidden = !match;
        if (match) shown++;
      });
      if (status) {
        status.textContent = f === "all" ? "" :
          "Showing " + shown + " " + chip.firstChild.textContent.trim().toLowerCase() + " project" + (shown === 1 ? "" : "s") + ".";
      }
    });
  }
})();
"""


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("json_path", nargs="?", default=DEFAULT_JSON, help="portfolio JSON (default: %(default)s)")
    ap.add_argument("--out", default=DEFAULT_OUT, help="output directory (default: %(default)s)")
    ap.add_argument("--updated", default="November 2026", help='footer "last updated" text')
    args = ap.parse_args(argv)

    with open(args.json_path, encoding="utf-8") as f:
        data = json.load(f)

    os.makedirs(args.out, exist_ok=True)
    os.makedirs(os.path.join(args.out, "projects"), exist_ok=True)
    outputs = {
        "index.html": render_page(data, args.updated),
        os.path.join("projects", "index.html"): render_projects_page(data, args.updated),
        "style.css": CSS,
        "main.js": JS,
    }
    for name, text in outputs.items():
        path = os.path.join(args.out, name)
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
        print(f"wrote {os.path.relpath(path, REPO)} ({len(text.encode('utf-8')):,} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
