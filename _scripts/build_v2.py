#!/usr/bin/env python3
"""Build the portfolio site (the V2 "Modern" design) from _data/portfolio.json.

Stdlib only. By default writes into the repo root, which GitHub Pages serves:

    index.html               home page
    projects/index.html      all projects, with category filters
    404.html                 not-found page (root-absolute paths; served at any depth)
    publications/index.html  redirect stub for the old al-folio URL -> /#publications
    cv/index.html            redirect stub for the old al-folio URL -> /#experience
    assets/css/style.css     shared stylesheet (linked with a ?v=<hash> cache-buster)

No Jekyll front matter, so Jekyll (if it runs) copies the files verbatim. Asset
paths are relative ("assets/..." from the home page, "../assets/..." from
projects/), so the pages also work under `python3 -m http.server` run from the
repo root. Content edits only need a change to the JSON and a rebuild.

Usage (from anywhere):
    python3 -I _scripts/build_v2.py [path/to/portfolio.json] [--out DIR]
"""

import argparse
import hashlib
import html
import re
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SITE_URL = "https://maryamhonari.github.io"
LAST_UPDATED = "November 2026"
OG_IMAGE = "assets/img/projects/afm-image-gen.jpg"

CATEGORIES = [("industry", "Industry"), ("research", "Research"), ("academic", "Academic")]
CATEGORY_LABEL = dict(CATEGORIES)

# Home-page anchors shown in the top nav (after the prominent "Projects" link).
NAV = [
    ("work", "Work"),
    ("publications", "Publications"),
    ("experience", "Experience"),
    ("education", "Education"),
    ("honors", "Honors"),
]

# Name variants to bold in author lists (longest first).
SELF_NAMES = ["Maryam Honari-Jahromi", "Maryam Honari"]


def md_bold(html_text):
    """Turn **text** into <strong>text</strong> and [text](https://url) into a link.

    Input is already HTML-escaped, so URLs keep their &amp; escaping inside href.
    """
    html_text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", html_text)
    return re.sub(r"\[([^\]]+)\]\((https?://[^)\s]+)\)", r'<a href="\2" rel="noopener">\1</a>', html_text)


def esc(value):
    return html.escape("" if value is None else str(value), quote=True)


# Path from the page being rendered to the site root. Each render_* page function
# sets it first: "" for the home page, "../" for projects/, "/" for 404.html.
ROOT = ""

# Shared stylesheet location (relative to the site root).
CSS_PATH = "assets/css/style.css"

FAVICON = (
    "data:image/svg+xml,"
    "%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'%3E"
    "%3Crect width='64' height='64' rx='14' fill='%234338ca'/%3E"
    "%3Ctext x='32' y='42' text-anchor='middle' font-family='system-ui,-apple-system,Segoe UI,Arial,sans-serif' "
    "font-size='28' font-weight='700' fill='%23fff' letter-spacing='-1'%3EMH%3C/text%3E%3C/svg%3E"
)



_REPO_DIR = __import__("pathlib").Path(__file__).resolve().parent.parent


def _version_tag(repo_path):
    """Short content hash for local images, so browsers fetch a fresh copy when a file changes."""
    import hashlib as _h
    p = _REPO_DIR / repo_path.split("?", 1)[0].split("#", 1)[0].lstrip("/")
    if p.suffix.lower() in (".jpg", ".jpeg", ".png", ".gif", ".webp", ".svg") and p.is_file():
        return "?v=" + _h.sha1(p.read_bytes()).hexdigest()[:8]
    return ""


def href(url):
    """Escape a URL; make repo-local paths relative to the current page."""
    url = (url or "").strip()
    if not url.startswith(("http://", "https://", "mailto:", "#", "../", "./", "/")):
        url = ROOT + url + _version_tag(url)
    return esc(url)


def is_external(url):
    return (url or "").startswith(("http://", "https://"))


def hue_for(key):
    """Deterministic hue (indigo/teal/violet family) for a cover gradient."""
    n = int(hashlib.sha1(key.encode("utf-8")).hexdigest()[:6], 16)
    palette = [228, 240, 250, 262, 275, 190, 200, 172, 214]
    return palette[n % len(palette)]


# --------------------------------------------------------------------------- icons
def icon(name):
    paths = {
        "github": '<path fill="currentColor" d="M8 0C3.58 0 0 3.58 0 8c0 3.54 2.29 6.53 5.47 7.59.4.07.55-.17.55-.38 0-.19-.01-.82-.01-1.49-2.01.37-2.53-.49-2.69-.94-.09-.23-.48-.94-.82-1.13-.28-.15-.68-.52-.01-.53.63-.01 1.08.58 1.23.82.72 1.21 1.87.87 2.33.66.07-.52.28-.87.51-1.07-1.78-.2-3.64-.89-3.64-3.95 0-.87.31-1.59.82-2.15-.08-.2-.36-1.02.08-2.12 0 0 .67-.21 2.2.82.64-.18 1.32-.27 2-.27.68 0 1.36.09 2 .27 1.53-1.04 2.2-.82 2.2-.82.44 1.1.16 1.92.08 2.12.51.56.82 1.27.82 2.15 0 3.07-1.87 3.75-3.65 3.95.29.25.54.73.54 1.48 0 1.07-.01 1.93-.01 2.2 0 .21.15.46.55.38A8.01 8.01 0 0016 8c0-4.42-3.58-8-8-8z"/>',
        "linkedin": '<path fill="currentColor" d="M0 1.15C0 .51.53 0 1.18 0h13.64C15.47 0 16 .51 16 1.15v13.7c0 .64-.53 1.15-1.18 1.15H1.18C.53 16 0 15.49 0 14.85V1.15zm4.94 12.24V6.17H2.54v7.22h2.4zm-1.2-8.21c.84 0 1.36-.55 1.36-1.25-.02-.71-.52-1.25-1.34-1.25-.82 0-1.36.54-1.36 1.25 0 .7.52 1.25 1.33 1.25h.01zm4.91 8.21V9.36c0-.22.02-.43.08-.59.17-.43.57-.88 1.23-.88.87 0 1.22.66 1.22 1.63v3.87h2.4V9.25c0-2.22-1.18-3.25-2.76-3.25-1.28 0-1.85.7-2.17 1.19V6.17h-2.4c.03.68 0 7.22 0 7.22h2.4z"/>',
        "scholar": '<path fill="currentColor" d="M8 1 0 5.2l8 4.2 6.4-3.36V10.5h1.6V5.2L8 1zM3 8.1v3.2C3 12.6 5.24 14 8 14s5-1.4 5-2.7V8.1L8 10.7 3 8.1z"/>',
        "cv": '<path fill="none" stroke="currentColor" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round" d="M9.5 1.5H4A1.5 1.5 0 002.5 3v10A1.5 1.5 0 004 14.5h8a1.5 1.5 0 001.5-1.5V5.5l-4-4zM9.5 1.5v4h4M5.5 9h5M5.5 11.5h3.5"/>',
        "mail": '<path fill="none" stroke="currentColor" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round" d="M2 3.5h12v9H2zM2.3 4l5.7 4.6L13.7 4"/>',
        "pin": '<path fill="none" stroke="currentColor" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round" d="M8 14.5s4.5-4.2 4.5-8a4.5 4.5 0 00-9 0c0 3.8 4.5 8 4.5 8z"/><circle cx="8" cy="6.5" r="1.6" fill="none" stroke="currentColor" stroke-width="1.4"/>',
        "arrow": '<path fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" d="M5 11 11 5M6 5h5v5"/>',
        "twitter": '<path fill="currentColor" d="M12.6.75h2.45L9.7 6.88 16 15.25h-4.94L7.2 10.2l-4.43 5.05H.32l5.73-6.55L0 .75h5.06l3.5 4.63L12.6.75zm-.86 13.03h1.36L4.32 2.15H2.86l8.88 11.63z"/>',
    }
    return f'<svg class="icon" viewBox="0 0 16 16" width="16" height="16" aria-hidden="true" focusable="false">{paths[name]}</svg>'


def link_icon(label, url):
    low = label.lower()
    if "github" in low or "code" in low or "github.com" in (url or ""):
        return icon("github")
    if "pdf" in low or "paper" in low or "thesis" in low:
        return icon("cv")
    return icon("arrow")


# --------------------------------------------------------------------------- pieces
def cover(project, size_class, alt_suffix=""):
    """16:9 cover: gradient placeholder underneath, image on top (hidden if missing)."""
    pid = project["id"]
    alt = f'Cover image for {project["title"]}{alt_suffix}'
    org_short = project.get("org", "").split(" (")[0]
    return (
        f'<div class="cover {size_class}" style="--h:{hue_for(pid)}">'
        f'<span class="cover-ph" aria-hidden="true"><span>{esc(org_short)}</span></span>'
        f'<img class="cover-img" src="{href(project.get("image") or f"assets/img/projects/{pid}.jpg")}" '
        f'alt="{esc(alt)}" width="1200" height="675" loading="lazy" decoding="async">'
        f"</div>"
    )


def link_buttons(links, cls="btn btn-sm"):
    out = []
    for ln in links or []:
        label, url = ln.get("label", "Link"), ln.get("url")
        if not url:
            continue
        rel = ' rel="noopener"' if is_external(url) else ""
        out.append(f'<a class="{cls}" href="{href(url)}"{rel}>{link_icon(label, url)}<span>{esc(label)}</span></a>')
    return "".join(out)


def meta_line(project):
    return f'<p class="meta">{esc(project.get("org"))} <span aria-hidden="true">·</span> {esc(project.get("period"))}</p>'


def render_nav(profile, page):
    """page is "home", "projects", "blog" or "404"; anchors point back to the home page elsewhere."""
    home, proj_href, blog_href, brand_href = {
        "home": ("", "projects/", "blog/", "#top"),
        "projects": ("../", "./", "../blog/", "../"),
        "blog": ("../", "../projects/", "./", "../"),
        "post": ("../../", "../../projects/", "../", "../../"),
        "404": ("/", "/projects/", "/blog/", "/"),
    }[page]
    def cur(name):
        return ' aria-current="page"' if page == name else ""
    links = f'<li><a class="nav-cta" href="{proj_href}"{cur("projects")}>Projects</a></li>'
    blog_cur = ' aria-current="page"' if page in ("blog", "post") else ""
    links += f'<li><a class="nav-cta" href="{blog_href}"{blog_cur}>Blog</a></li>'
    links += "".join(f'<li><a href="{home}#{a}">{esc(t)}</a></li>' for a, t in NAV)
    return f"""<header class="site-nav">
  <nav class="container nav-inner" aria-label="Primary">
    <a class="brand" href="{brand_href}">{esc(profile["name"])}</a>
    <ul class="nav-links">{links}</ul>
  </nav>
</header>"""


def render_hero(profile, competencies):
    links = profile.get("links", {})
    buttons = []
    if profile.get("cv_pdf"):
        buttons.append(f'<a class="btn btn-primary" href="{href(profile["cv_pdf"])}">{icon("cv")}<span>CV (PDF)</span></a>')
    for key, label in (("scholar", "Google Scholar"), ("github", "GitHub"), ("linkedin", "LinkedIn")):
        if links.get(key):
            buttons.append(f'<a class="btn" href="{href(links[key])}" rel="noopener">{icon(key)}<span>{label}</span></a>')
    chips = "".join(f"<li>{esc(c)}</li>" for c in competencies)
    return f"""<section class="hero container" aria-labelledby="hero-name">
  <div class="hero-text">
    <p class="eyebrow">{esc(profile.get("title"))}</p>
    <h1 id="hero-name">{esc(profile["name"])}</h1>
    <p class="tagline">{esc(profile.get("tagline"))}</p>
    <p class="summary">{md_bold(esc(profile.get("summary")))}</p>
    <div class="actions">{"".join(buttons)}</div>
    <ul class="hero-facts">
      <li>{icon("pin")}<span>{esc(profile.get("location"))}</span></li>
      <li>{icon("mail")}<span class="email" aria-label="Email address, obfuscated">{esc(profile.get("email_obfuscated"))}</span></li>
    </ul>
  </div>
  <div class="hero-photo">
    <img src="{href(profile["photo"])}" alt="Portrait of {esc(profile["name"])}" width="1685" height="1920" fetchpriority="high">
  </div>
  <div class="hero-chips">
    <h2 class="visually-hidden">Core competencies</h2>
    <ul class="chips">{chips}</ul>
  </div>
</section>"""


def section_head(anchor, kicker, title, lede=None, level=2):
    lede_html = f'<p class="lede">{esc(lede)}</p>' if lede else ""
    return (
        f'<div class="section-head"><p class="kicker">{esc(kicker)}</p>'
        f'<h{level} id="{anchor}-title">{esc(title)}</h{level}>{lede_html}</div>'
    )


def render_featured(projects):
    cards = []
    for p in projects:
        if not p.get("featured"):
            continue
        cards.append(f"""<li class="feature-card">
  <article aria-labelledby="f-{esc(p["id"])}">
    {cover(p, "cover-lg")}
    <div class="feature-body">
      <span class="badge badge-{esc(p.get("category"))}">{esc(CATEGORY_LABEL.get(p.get("category"), p.get("category")))}</span>
      <h3 id="f-{esc(p["id"])}">{esc(p["title"])}</h3>
      {meta_line(p)}
      <p>{esc(p.get("blurb"))}</p>
      <div class="link-row">{link_buttons(p.get("links"))}<a class="btn btn-sm btn-ghost" href="projects/#p-{esc(p["id"])}">More details<span class="visually-hidden"> about {esc(p["title"])}</span></a></div>
    </div>
  </article>
</li>""")
    return f"""<section id="work" class="section container" aria-labelledby="work-title">
  {section_head("work", "Featured", "Selected work", "Highlights from shipped products, open-source tooling and published research.")}
  <ul class="feature-grid" role="list">{"".join(cards)}</ul>
  <div class="see-all"><a class="btn btn-primary btn-lg" href="projects/">See all {len(projects)} projects <span aria-hidden="true">→</span></a></div>
</section>"""


def render_projects(projects):
    counts = {k: sum(1 for p in projects if p.get("category") == k) for k, _ in CATEGORIES}
    chips = [f'<button type="button" class="filter" data-filter="all" aria-pressed="true">All <span class="count">{len(projects)}</span></button>']
    for key, label in CATEGORIES:
        chips.append(f'<button type="button" class="filter" data-filter="{key}" aria-pressed="false">{label} <span class="count">{counts[key]}</span></button>')
    cards = []
    for p in projects:
        pid = esc(p["id"])
        tags = "".join(f"<li>{esc(t)}</li>" for t in p.get("tags", []))
        links = link_buttons(p.get("links"))
        links_html = f'<div class="link-row">{links}</div>' if links else ""
        cards.append(f"""<li class="project-card" id="p-{pid}" data-category="{esc(p.get("category"))}">
  <article aria-labelledby="pt-{pid}">
    {cover(p, "cover-sm")}
    <div class="card-body">
      <span class="badge badge-{esc(p.get("category"))}">{esc(CATEGORY_LABEL.get(p.get("category"), p.get("category")))}</span>
      <h3 id="pt-{pid}">{esc(p["title"])}</h3>
      {meta_line(p)}
      <p class="blurb">{esc(p.get("blurb"))}</p>
      <details class="card-details">
        <summary>Details<span class="visually-hidden"> about {esc(p["title"])}</span></summary>
        <div class="details-body">
          <p>{esc(p.get("description"))}</p>
          <ul class="tags" aria-label="Tags">{tags}</ul>
          {links_html}
        </div>
      </details>
    </div>
  </article>
</li>""")
    return f"""<section id="projects" class="section section-first container" aria-labelledby="projects-title">
  <p class="crumb"><a href="../">← Back to home</a></p>
  {section_head("projects", "Portfolio", f"All {len(projects)} projects", "Industry, research and academic work, newest first. Open a card's details for the full description, tags and links.", level=1)}
  <div class="filters" id="project-filters" role="group" aria-label="Filter projects by category" hidden>{"".join(chips)}</div>
  <p class="visually-hidden" id="filter-status" role="status" aria-live="polite"></p>
  <ul class="project-grid" id="project-grid" role="list">{"".join(cards)}</ul>
</section>"""


def bold_self(authors):
    text = esc(authors)
    for name in SELF_NAMES:
        e = esc(name)
        if e in text:
            return text.replace(e, f"<strong>{e}</strong>", 1)
    return text


def render_publications(pubs, projects_by_id):
    items = []
    for pub in sorted(pubs, key=lambda x: -int(x.get("year") or 0)):
        proj = projects_by_id.get(pub.get("project_id"))
        thumb = cover(proj, "cover-thumb") if proj else ""
        authors = f'<p class="authors">{bold_self(pub["authors"])}</p>' if pub.get("authors") else ""
        note = f'<p class="note">{esc(pub["note"])}</p>' if pub.get("note") else ""
        links = []
        for ln in pub.get("links", []):
            rel = ' rel="noopener"' if is_external(ln.get("url")) else ""
            links.append(f'<a class="bracket" href="{href(ln.get("url"))}"{rel}>{esc(ln.get("label"))}</a>')
        abstract = ""
        if pub.get("abstract"):
            abstract = (
                f'<details class="abstract"><summary class="bracket">Abstract</summary>'
                f'<p>{esc(pub["abstract"])}</p></details>'
            )
        items.append(f"""<li class="pub" id="pub-{esc(pub.get("id"))}">
  {thumb}
  <div class="pub-body">
    <p class="pub-title">{esc(pub.get("title"))}</p>
    {authors}
    <p class="venue"><em>{esc(pub.get("venue"))}</em>, {esc(pub.get("year"))}</p>
    {note}
    <div class="pub-links">{"".join(links)}{abstract}</div>
  </div>
</li>""")
    return f"""<section id="publications" class="section container" aria-labelledby="publications-title">
  {section_head("publications", "Research", "Publications")}
  <ol class="pub-list" reversed>{"".join(items)}</ol>
</section>"""


def render_experience(experience):
    items = []
    for job in experience:
        team = f'<p class="team">{esc(job["team"])}</p>' if job.get("team") else ""
        bullets = "".join(f"<li>{esc(b)}</li>" for b in job.get("bullets", []))
        links = link_buttons(job.get("links"), cls="text-link")
        links_html = f'<div class="exp-links">{links}</div>' if links else ""
        items.append(f"""<li class="tl-item">
  <div class="tl-when"><span>{esc(job.get("start"))} – {esc(job.get("end"))}</span><span class="tl-loc">{esc(job.get("location"))}</span></div>
  <div class="tl-body">
    <h3>{esc(job.get("role"))} <span class="at">· {esc(job.get("org"))}</span></h3>
    {team}
    <ul class="bullets">{bullets}</ul>
    {links_html}
  </div>
</li>""")
    return f"""<section id="experience" class="section container" aria-labelledby="experience-title">
  {section_head("experience", "Career", "Experience")}
  <ol class="timeline">{"".join(items)}</ol>
</section>"""


def render_education(education, skills):
    cards = []
    for ed in education:
        school = esc(ed.get("school"))
        if ed.get("url"):
            school = f'<a href="{href(ed["url"])}" rel="noopener">{school}</a>'
        cards.append(f"""<li class="edu-card">
  <p class="edu-years">{esc(ed.get("years"))}</p>
  <h3>{esc(ed.get("degree"))}</h3>
  <p class="edu-school">{school} <span aria-hidden="true">·</span> {esc(ed.get("location"))}</p>
  <p class="edu-detail">{esc(ed.get("detail"))}</p>
</li>""")
    groups = [("languages", "Languages"), ("ml", "ML & GPU"), ("infra", "Infrastructure & tools")]
    skill_html = "".join(
        f'<div class="skill-group"><h3>{label}</h3><ul class="tags">{"".join(f"<li>{esc(s)}</li>" for s in skills.get(key, []))}</ul></div>'
        for key, label in groups
        if skills.get(key)
    )
    return f"""<section id="education" class="section container" aria-labelledby="education-title">
  {section_head("education", "Background", "Education & skills")}
  <div class="edu-layout">
    <ul class="edu-list" role="list">{"".join(cards)}</ul>
    <div class="skills" aria-label="Skills">{skill_html}</div>
  </div>
</section>"""


def render_honors(items):
    rows = []
    for it in items:
        text = esc(it.get("text"))
        if it.get("url"):
            text = f'<a href="{href(it["url"])}" rel="noopener">{text}</a>'
        rows.append(f'<li><span class="h-year">{esc(it.get("year"))}</span><span class="h-text">{text}</span></li>')
    return f"""<section id="honors" class="section container" aria-labelledby="honors-title">
  {section_head("honors", "Recognition", "Talks & honors")}
  <ul class="honors" role="list">{"".join(rows)}</ul>
</section>"""


def render_footer(profile):
    links = profile.get("links", {})
    social = []
    for key, label in (("github", "GitHub"), ("linkedin", "LinkedIn"), ("scholar", "Google Scholar"), ("twitter", "Twitter / X")):
        if links.get(key):
            social.append(f'<li><a href="{href(links[key])}" rel="noopener" aria-label="{label}">{icon(key)}</a></li>')
    return f"""<footer class="site-footer">
  <div class="container footer-inner">
    <div>
      <p class="footer-name">{esc(profile["name"])}</p>
      <p class="footer-mail">{icon("mail")}<span class="email">{esc(profile.get("email_obfuscated"))}</span></p>
    </div>
    <ul class="social" role="list">{"".join(social)}</ul>
    <p class="updated">Last updated {LAST_UPDATED}</p>
  </div>
</footer>"""


HEAD_SCRIPT = (
    "document.documentElement.classList.add('js');"
    "document.addEventListener('error',function(e){var t=e.target;"
    "if(t&&t.classList&&t.classList.contains('cover-img')){t.classList.add('is-missing');}},true);"
)

BODY_SCRIPT = """(function () {
  var bar = document.getElementById('project-filters');
  var grid = document.getElementById('project-grid');
  var status = document.getElementById('filter-status');
  if (!bar || !grid) return;
  var cards = Array.prototype.slice.call(grid.children);
  var buttons = Array.prototype.slice.call(bar.querySelectorAll('button[data-filter]'));
  bar.hidden = false;
  bar.addEventListener('click', function (e) {
    var btn = e.target.closest('button[data-filter]');
    if (!btn) return;
    var f = btn.getAttribute('data-filter'), n = 0;
    buttons.forEach(function (b) { b.setAttribute('aria-pressed', b === btn ? 'true' : 'false'); });
    cards.forEach(function (c) {
      var show = f === 'all' || c.getAttribute('data-category') === f;
      c.hidden = !show;
      if (show) n++;
    });
    if (status) status.textContent = n + (n === 1 ? ' project' : ' projects') + ' shown';
  });
  // Opening a "More details" link from a featured card expands that card's details.
  function openFromHash() {
    var id = location.hash.slice(1);
    if (id.indexOf('p-') !== 0) return;
    var card = document.getElementById(id);
    if (!card) return;
    if (card.hidden) buttons[0].click();
    var d = card.querySelector('details');
    if (d) d.open = true;
  }
  window.addEventListener('hashchange', openFromHash);
  openFromHash();
})();"""


def css_href():
    """Stylesheet URL for the current page, with a content-hash cache-buster."""
    return f"{ROOT}{CSS_PATH}?v={hashlib.sha1(CSS.encode('utf-8')).hexdigest()[:8]}"


def page_shell(data, page, title, desc, canonical, main_html, script="", robots=None, head_extra="", og_override=None):
    profile = data["profile"]
    projects = data.get("projects", [])
    og_image = f"{SITE_URL}/{OG_IMAGE}"
    og_proj = next((x for x in projects if x.get("image") == OG_IMAGE), None)
    og_alt = f'Cover image for {og_proj["title"]}' if og_proj else profile["name"]
    og_type = {"home": "profile", "post": "article"}.get(page, "website")
    if og_override:
        og_image, og_alt = og_override
    script_html = f"<script>\n{script}\n</script>\n" if script else ""
    robots_html = f'\n<meta name="robots" content="{robots}">' if robots else ""
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<meta name="author" content="{esc(profile["name"])}">
<meta name="color-scheme" content="light dark">
<meta name="theme-color" content="#fafafa" media="(prefers-color-scheme: light)">
<meta name="theme-color" content="#0b0d12" media="(prefers-color-scheme: dark)">
<link rel="canonical" href="{esc(canonical)}">
<link rel="icon" href="{FAVICON}" type="image/svg+xml">{robots_html}
<meta property="og:type" content="{og_type}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{esc(canonical)}">
<meta property="og:image" content="{esc(og_image)}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="675">
<meta property="og:image:alt" content="{esc(og_alt)}">
<meta name="twitter:card" content="summary_large_image">
<link rel="stylesheet" href="{esc(css_href())}">
<script>{HEAD_SCRIPT}</script>{head_extra}
</head>
<body id="top">
<a class="skip-link" href="#main">Skip to content</a>
{render_nav(profile, page)}
<main id="main">
{main_html}
</main>
{render_footer(profile)}
{script_html}</body>
</html>
"""


def render_home(data):
    global ROOT
    ROOT = ""
    profile = data["profile"]
    projects = data.get("projects", [])
    by_id = {p["id"]: p for p in projects}
    main_html = "\n".join(
        [
            render_hero(profile, data.get("competencies", [])),
            render_featured(projects),
            render_publications(data.get("publications", []), by_id),
            render_experience(data.get("experience", [])),
            render_education(data.get("education", []), data.get("skills", {})),
            render_honors(data.get("talks_honors", [])),
        ]
    )
    title = f'{profile["name"]} | {profile.get("title", "")}'
    desc = profile.get("tagline") or profile.get("summary", "").replace("**", "")
    return page_shell(data, "home", title, desc, f"{SITE_URL}/", main_html)


def render_projects_page(data):
    global ROOT
    ROOT = "../"
    profile = data["profile"]
    projects = data.get("projects", [])
    title = f'Projects | {profile["name"]}'
    desc = (
        f'All {len(projects)} projects by {profile["name"]}: industry, research and academic work '
        "in generative vision, language modeling and reinforcement learning."
    )
    return page_shell(data, "projects", title, desc, f"{SITE_URL}/projects/",
                      render_projects(projects), BODY_SCRIPT)


def render_blog(posts):
    """Blog index: one card per post, newest first. A post links out ("url") or to a local path."""
    posts = sorted(posts, key=lambda x: x.get("date", ""), reverse=True)
    items = []
    for it in posts:
        url = it.get("url", "")
        ext = ' rel="noopener"' if is_external(url) else ""
        title = esc(it.get("title"))
        title_html = f'<a href="{href(url)}"{ext}>{title}</a>' if url else title
        meta = " <span aria-hidden=\"true\">·</span> ".join(
            esc(x) for x in (it.get("date_label") or it.get("date"), it.get("venue")) if x)
        summary = f'<p class="post-summary">{md_bold(esc(it["summary"]))}</p>' if it.get("summary") else ""
        tags = "".join(f"<li>{esc(t)}</li>" for t in it.get("tags", []))
        tags_html = f'<ul class="tags" role="list">{tags}</ul>' if tags else ""
        items.append(f'<li class="post"><p class="meta">{meta}</p><h2 class="post-title">{title_html}</h2>{summary}{tags_html}</li>')
    body = (f'<ul class="posts" role="list">{"".join(items)}</ul>' if items
            else '<p class="lede">Posts are coming soon.</p>')
    return f"""<section id="blog" class="section section-first container" aria-labelledby="blog-title">
  {section_head("blog", "Writing", "Blog", "Notes on visual generation, language modeling, reinforcement learning and research engineering." if items else None, level=1)}
  {body}
</section>"""


POSTS_DIR = REPO / "_posts"
MATHJAX = """
<script>window.MathJax = { tex: { inlineMath: [["$", "$"]], displayMath: [["$$", "$$"]] } };</script>
<script defer src="https://cdn.jsdelivr.net/npm/mathjax@3/es5/tex-chtml.js"></script>"""


def parse_front_matter(text):
    """Split '---' YAML-ish front matter (flat key: value / [list] lines) from the body."""
    meta = {}
    if text.startswith("---"):
        head, _, text = text[3:].partition("\n---")
        text = text.lstrip("\n")
        for line in head.strip().splitlines():
            key, _, val = line.partition(":")
            val = val.strip()
            if val.startswith("[") and val.endswith("]"):
                val = [x.strip().strip('"\'') for x in val[1:-1].split(",") if x.strip()]
            else:
                val = val.strip('"\'')
            meta[key.strip()] = val
    return meta, text


def md_to_html(text):
    """Markdown -> HTML, keeping $...$ / $$...$$ math intact for MathJax."""
    import markdown  # only needed when there are posts (pip install markdown)
    stash = []
    def keep(m):
        stash.append(html.escape(m.group(0), quote=False))
        return f"@@MATH{len(stash) - 1}@@"
    text = re.sub(r"\$\$.+?\$\$", keep, text, flags=re.S)
    text = re.sub(r"(?<![\\$])\$(?!\s)[^$\n]+?(?<!\s)\$", keep, text)
    out = markdown.markdown(text, extensions=["tables", "fenced_code", "toc", "sane_lists"],
                            extension_configs={"toc": {"permalink": False}})
    out = re.sub(r"<p>(@@MATH\d+@@)</p>", r'<div class="math-display">\1</div>', out)
    out = re.sub(r"<table>", '<div class="table-wrap"><table>', out).replace("</table>", "</table></div>")
    out = re.sub(r'<a href="(https?://[^"]+)"', r'<a href="\1" rel="noopener"', out)
    out = re.sub(r"<img ", '<img loading="lazy" decoding="async" ', out)
    return re.sub(r"@@MATH(\d+)@@", lambda m: stash[int(m.group(1))], out)


def load_posts():
    """Each post is _posts/<slug>/index.md; it is published at blog/<slug>/ (images live there too)."""
    posts = []
    for md in sorted(POSTS_DIR.glob("*/index.md")):
        meta, body = parse_front_matter(md.read_text(encoding="utf-8"))
        if str(meta.get("draft", "")).lower() == "true":
            continue
        slug = md.parent.name
        first_img = re.search(r"!\[[^\]]*\]\(([^)\s]+)\)", body)
        posts.append({"slug": slug, "meta": meta, "body": body,
                      "image": f"blog/{slug}/{first_img.group(1)}" if first_img else None,
                      "title": meta.get("title", slug), "date": str(meta.get("date", "")),
                      "url": f"./{slug}/", "summary": meta.get("summary") or meta.get("description", ""),
                      "tags": meta.get("tags", [])[:6] if isinstance(meta.get("tags"), list) else []})
    return posts


def render_post_page(data, post):
    global ROOT
    ROOT = "../../"
    profile = data["profile"]
    meta = post["meta"]
    words = len(re.findall(r"\w+", post["body"]))
    minutes = max(1, round(words / 230))
    tags = "".join(f"<li>{esc(t)}</li>" for t in post["tags"])
    main_html = f"""<article class="section section-first container post-page" aria-labelledby="post-title">
  <p class="kicker"><a href="../">← All posts</a></p>
  <h1 id="post-title">{esc(post["title"])}</h1>
  <p class="meta">{esc(profile["name"])} <span aria-hidden="true">·</span> <time datetime="{esc(post["date"])}">{esc(post["date"])}</time> <span aria-hidden="true">·</span> {minutes} min read</p>
  {f'<ul class="tags" role="list">{tags}</ul>' if tags else ""}
  <div class="prose">
{md_to_html(post["body"])}
  </div>
  <p class="post-back"><a class="btn" href="../">← Back to all posts</a></p>
</article>"""
    og = (f'{SITE_URL}/{post["image"]}', post["title"]) if post["image"] else None
    head = MATHJAX if str(meta.get("math", "")).lower() == "true" else ""
    return page_shell(data, "post", f'{post["title"]} | {profile["name"]}', post["summary"],
                      f'{SITE_URL}/blog/{post["slug"]}/', main_html, head_extra=head, og_override=og)


def render_blog_page(data):
    global ROOT
    ROOT = "../"
    profile = data["profile"]
    title = f'Blog | {profile["name"]}'
    desc = f'Blog posts by {profile["name"]}.'
    return page_shell(data, "blog", title, desc, f"{SITE_URL}/blog/", render_blog(data.get("blog", []) + load_posts()))


def render_404(data):
    """Not-found page. GitHub Pages serves it at any depth, so all paths are root-absolute."""
    global ROOT
    ROOT = "/"
    profile = data["profile"]
    main_html = f"""<section class="section section-first container notfound" aria-labelledby="nf-title">
  <div class="section-head"><p class="kicker">Error 404</p>
  <h1 id="nf-title">Page not found</h1>
  <p class="lede">The page you were looking for doesn't exist or has moved. The site was recently redesigned, so older links may point to pages that are gone.</p></div>
  <div class="actions"><a class="btn btn-primary" href="/">Back to home</a><a class="btn" href="/projects/">See all projects</a><a class="btn" href="/#publications">Publications</a></div>
</section>"""
    return page_shell(data, "404", f'Page not found | {profile["name"]}',
                      "This page could not be found.", f"{SITE_URL}/404.html", main_html, robots="noindex")


def render_redirect(target, label, profile):
    """Tiny redirect stub for an old al-folio URL (meta refresh + canonical + visible link)."""
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Redirecting to {esc(label)} | {esc(profile["name"])}</title>
<meta http-equiv="refresh" content="0; url={esc(target)}">
<link rel="canonical" href="{SITE_URL}/">
<meta name="robots" content="noindex">
<link rel="icon" href="{FAVICON}" type="image/svg+xml">
<link rel="stylesheet" href="{esc("/" + CSS_PATH)}">
</head>
<body>
<main class="section section-first container">
  <p class="lede">This page has moved. Redirecting to <a href="{esc(target)}">{esc(label)}</a>&hellip;</p>
</main>
</body>
</html>
"""


CSS = r"""/* maryamhonari.github.io | generated by _scripts/build_v2.py; edit there, not here. */
:root {
  --bg: #fafafa;
  --surface: #ffffff;
  --surface-2: #f4f4f6;
  --text: #0f1222;
  --muted: #4b5163;
  --faint: #5f6578;
  --border: #e6e6eb;
  --accent: #4338ca;
  --accent-strong: #3730a3;
  --accent-soft: #eef0ff;
  --accent-ink: #ffffff;
  --teal: #0f766e;
  --violet: #6d28d9;
  --shadow: 0 1px 2px rgba(15, 18, 34, .04), 0 8px 24px -12px rgba(15, 18, 34, .12);
  --shadow-hover: 0 2px 4px rgba(15, 18, 34, .05), 0 18px 40px -16px rgba(15, 18, 34, .22);
  --radius: 16px;
  --radius-sm: 10px;
  --ph-l1: 93%;
  --ph-l2: 84%;
  --ph-ink: rgba(30, 27, 75, .55);
  --font: "Inter", "InterVariable", ui-sans-serif, system-ui, -apple-system, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
  --mono: ui-monospace, "SF Mono", SFMono-Regular, Menlo, Consolas, monospace;
  color-scheme: light dark;
}
@media (prefers-color-scheme: dark) {
  :root {
    --bg: #0b0d12;
    --surface: #12151d;
    --surface-2: #181c26;
    --text: #e8eaf0;
    --muted: #a6acbb;
    --faint: #8d93a3;
    --border: #252a36;
    --accent: #a5b4fc;
    --accent-strong: #c7d2fe;
    --accent-soft: #1d2140;
    --accent-ink: #0b0d12;
    --teal: #5eead4;
    --violet: #c4b5fd;
    --shadow: 0 1px 2px rgba(0, 0, 0, .3), 0 8px 24px -12px rgba(0, 0, 0, .5);
    --shadow-hover: 0 2px 4px rgba(0, 0, 0, .35), 0 18px 40px -16px rgba(0, 0, 0, .7);
    --ph-l1: 22%;
    --ph-l2: 14%;
    --ph-ink: rgba(224, 231, 255, .6);
  }
}

*, *::before, *::after { box-sizing: border-box; }
[hidden] { display: none !important; }
html { scroll-behavior: smooth; scroll-padding-top: 5rem; -webkit-text-size-adjust: 100%; }
body {
  margin: 0;
  background: var(--bg);
  color: var(--text);
  font-family: var(--font);
  font-size: 1rem;
  line-height: 1.65;
  font-feature-settings: "cv11", "ss01";
  -webkit-font-smoothing: antialiased;
  text-rendering: optimizeLegibility;
}
img { max-width: 100%; height: auto; display: block; }
a { color: var(--accent); text-decoration-thickness: 1px; text-underline-offset: 3px; }
a:hover { color: var(--accent-strong); }
:focus-visible { outline: 2px solid var(--accent); outline-offset: 3px; border-radius: 6px; }
h1, h2, h3 { line-height: 1.2; letter-spacing: -0.02em; margin: 0; }
p { margin: 0; }
ul, ol { margin: 0; padding: 0; }
.icon { width: 1em; height: 1em; flex: none; }
.visually-hidden {
  position: absolute !important; width: 1px; height: 1px; padding: 0; margin: -1px;
  overflow: hidden; clip: rect(0 0 0 0); white-space: nowrap; border: 0;
}
.container { width: min(1120px, 100% - 3rem); margin-inline: auto; }
.skip-link {
  position: absolute; left: 1rem; top: -3rem; z-index: 100;
  background: var(--accent); color: var(--accent-ink); padding: .5rem .9rem; border-radius: 8px;
  text-decoration: none; font-weight: 600;
}
.skip-link:focus { top: 1rem; }

/* ---------- nav ---------- */
.site-nav {
  position: sticky; top: 0; z-index: 50;
  background: color-mix(in srgb, var(--bg) 82%, transparent);
  backdrop-filter: saturate(180%) blur(12px);
  -webkit-backdrop-filter: saturate(180%) blur(12px);
  border-bottom: 1px solid color-mix(in srgb, var(--border) 70%, transparent);
}
.nav-inner { display: flex; align-items: center; justify-content: space-between; gap: 1.5rem; height: 3.75rem; }
.brand { font-weight: 650; letter-spacing: -0.01em; color: var(--text); text-decoration: none; white-space: nowrap; }
.nav-links { display: flex; gap: .25rem; list-style: none; overflow-x: auto; scrollbar-width: none; }
.nav-links::-webkit-scrollbar { display: none; }
.nav-links a {
  display: block; padding: .4rem .7rem; border-radius: 999px; font-size: .9rem;
  color: var(--muted); text-decoration: none; white-space: nowrap;
}
.nav-links a:hover { color: var(--text); background: var(--surface-2); }
.nav-links a.nav-cta { color: var(--accent); background: var(--accent-soft); font-weight: 600; margin-right: .35rem; }
.nav-links a.nav-cta:hover { color: var(--accent-strong); }
.nav-links a.nav-cta[aria-current="page"] { background: var(--accent); color: var(--accent-ink); }

/* ---------- hero ---------- */
.hero {
  display: grid; grid-template-columns: minmax(0, 1.55fr) minmax(0, 1fr);
  grid-template-areas: "text photo" "chips chips";
  gap: 2.5rem 4rem; align-items: center;
  padding-block: clamp(3rem, 8vw, 6.5rem) clamp(2.5rem, 5vw, 4rem);
}
.hero-text { grid-area: text; }
.hero-photo { grid-area: photo; justify-self: end; width: min(100%, 360px); position: relative; }
.hero-photo::before {
  content: ""; position: absolute; inset: -14px -14px 14px 14px; border-radius: 28px; z-index: -1;
  background: linear-gradient(135deg, var(--accent-soft), color-mix(in srgb, var(--teal) 18%, transparent));
}
.hero-photo img {
  width: 100%; aspect-ratio: 4 / 5; object-fit: cover; object-position: 50% 30%;
  border-radius: 24px; box-shadow: var(--shadow);
}
.hero-chips { grid-area: chips; }
.eyebrow {
  display: inline-block; font-size: .8rem; font-weight: 600; letter-spacing: .06em; text-transform: uppercase;
  color: var(--accent); margin-bottom: 1rem;
}
.hero h1 { font-size: clamp(2.6rem, 6vw, 4.25rem); font-weight: 700; letter-spacing: -0.035em; }
.tagline { font-size: clamp(1.15rem, 2vw, 1.4rem); line-height: 1.45; color: var(--text); margin-top: 1.1rem; max-width: 38ch; letter-spacing: -0.01em; }
.summary { color: var(--muted); margin-top: 1rem; max-width: 62ch; }
.summary strong { color: var(--text); font-weight: 600; }
.actions { display: flex; flex-wrap: wrap; gap: .6rem; margin-top: 1.75rem; }
.hero-facts { list-style: none; display: flex; flex-wrap: wrap; gap: .4rem 1.5rem; margin-top: 1.25rem; color: var(--faint); font-size: .9rem; }
.hero-facts li { display: inline-flex; align-items: center; gap: .45rem; }
.email { font-family: var(--mono); font-size: .85em; }

.btn {
  display: inline-flex; align-items: center; gap: .5rem;
  padding: .6rem 1rem; border-radius: 999px; font-size: .92rem; font-weight: 550; line-height: 1.2;
  color: var(--text); background: var(--surface); border: 1px solid var(--border);
  text-decoration: none; transition: border-color .15s, background-color .15s, transform .15s, box-shadow .15s;
}
.btn:hover { color: var(--text); border-color: color-mix(in srgb, var(--accent) 45%, var(--border)); box-shadow: var(--shadow); transform: translateY(-1px); }
.btn-primary { background: var(--accent); border-color: var(--accent); color: var(--accent-ink); }
.btn-primary:hover { background: var(--accent-strong); border-color: var(--accent-strong); color: var(--accent-ink); }
.btn-sm { padding: .42rem .8rem; font-size: .84rem; }
.btn-lg { padding: .8rem 1.4rem; font-size: 1rem; }
.btn-ghost { background: transparent; color: var(--accent); border-color: transparent; }
.btn-ghost:hover { color: var(--accent-strong); background: var(--accent-soft); border-color: transparent; box-shadow: none; }

.chips { list-style: none; display: flex; flex-wrap: wrap; gap: .5rem; }
.chips li {
  font-size: .85rem; padding: .38rem .8rem; border-radius: 999px;
  background: var(--accent-soft); color: var(--accent-strong); border: 1px solid color-mix(in srgb, var(--accent) 18%, transparent);
}

/* ---------- sections ---------- */
.section { padding-block: clamp(3rem, 7vw, 5.5rem); border-top: 1px solid var(--border); }
.section-head { margin-bottom: 2.25rem; max-width: 60ch; }
.kicker { font-size: .78rem; font-weight: 600; letter-spacing: .08em; text-transform: uppercase; color: var(--teal); margin-bottom: .5rem; }
.section-head h2 { font-size: clamp(1.75rem, 3.2vw, 2.35rem); font-weight: 700; letter-spacing: -0.03em; }
.lede { color: var(--muted); margin-top: .6rem; font-size: 1.05rem; }
.section-head h1 { font-size: clamp(2.2rem, 5vw, 3.25rem); font-weight: 700; letter-spacing: -0.035em; }
.section-first { border-top: 0; padding-top: clamp(2rem, 5vw, 3.5rem); }
.crumb { font-size: .9rem; margin-bottom: 1.25rem; }
.notfound { min-height: calc(100vh - 3.75rem - 11rem); }
.crumb a { text-decoration: none; font-weight: 550; }
.crumb a:hover { text-decoration: underline; }
.meta { color: var(--faint); font-size: .88rem; }

/* ---------- covers ---------- */
.cover {
  position: relative; aspect-ratio: 16 / 9; overflow: hidden; isolation: isolate;
  background:
    radial-gradient(120% 90% at 100% 0%, hsl(calc(var(--h) + 40) 80% var(--ph-l2) / .9), transparent 60%),
    radial-gradient(90% 80% at 0% 100%, hsl(calc(var(--h) - 30) 70% var(--ph-l2) / .8), transparent 60%),
    linear-gradient(135deg, hsl(var(--h) 70% var(--ph-l1)), hsl(calc(var(--h) + 20) 65% var(--ph-l2)));
}
.cover-ph {
  position: absolute; inset: 0; display: flex; align-items: flex-end; padding: 1rem 1.15rem; z-index: 0;
  background-image: radial-gradient(color-mix(in srgb, var(--ph-ink) 35%, transparent) 1px, transparent 1px);
  background-size: 18px 18px;
}
.cover-ph span { font-size: .78rem; font-weight: 600; letter-spacing: .06em; text-transform: uppercase; color: var(--ph-ink); }
.cover-img { position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; z-index: 1; color: transparent; font-size: 0; }
.cover-img.is-missing { display: none; }

/* ---------- featured ---------- */
.feature-grid { list-style: none; display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 1.75rem; }
.feature-card article {
  height: 100%; display: flex; flex-direction: column; background: var(--surface);
  border: 1px solid var(--border); border-radius: var(--radius); overflow: hidden; box-shadow: var(--shadow);
  transition: box-shadow .2s, transform .2s, border-color .2s;
}
.feature-card article:hover { box-shadow: var(--shadow-hover); transform: translateY(-2px); }
.feature-body { padding: 1.4rem 1.5rem 1.5rem; display: flex; flex-direction: column; gap: .55rem; flex: 1; }
.feature-body h3 { font-size: 1.3rem; font-weight: 650; }
.feature-body > p:not(.meta) { color: var(--muted); }
.link-row { display: flex; flex-wrap: wrap; gap: .45rem; margin-top: auto; padding-top: .6rem; }
.see-all { display: flex; justify-content: center; margin-top: 2.5rem; }

.badge {
  align-self: flex-start; font-size: .72rem; font-weight: 600; letter-spacing: .05em; text-transform: uppercase;
  padding: .18rem .55rem; border-radius: 6px; background: var(--surface-2); color: var(--muted);
}
.badge-industry { color: var(--accent); background: var(--accent-soft); }
.badge-research { color: var(--teal); background: color-mix(in srgb, var(--teal) 12%, transparent); }
.badge-academic { color: var(--violet); background: color-mix(in srgb, var(--violet) 12%, transparent); }

/* ---------- all projects ---------- */
.filters { display: flex; flex-wrap: wrap; gap: .5rem; margin-bottom: 1.75rem; }
.filter {
  font: inherit; font-size: .88rem; font-weight: 550; cursor: pointer;
  padding: .45rem .95rem; border-radius: 999px; border: 1px solid var(--border);
  background: var(--surface); color: var(--muted); transition: all .15s;
}
.filter:hover { color: var(--text); border-color: color-mix(in srgb, var(--accent) 40%, var(--border)); }
.filter[aria-pressed="true"] { background: var(--text); color: var(--bg); border-color: var(--text); }
.filter .count { font-variant-numeric: tabular-nums; margin-left: .2rem; font-weight: 500; }
.project-grid { list-style: none; display: grid; grid-template-columns: repeat(auto-fill, minmax(min(100%, 300px), 1fr)); gap: 1.25rem; align-items: start; }
.project-card article {
  background: var(--surface); border: 1px solid var(--border); border-radius: var(--radius); overflow: hidden;
  transition: box-shadow .2s, border-color .2s;
}
.project-card article:hover { box-shadow: var(--shadow); border-color: color-mix(in srgb, var(--accent) 25%, var(--border)); }
.project-card:target article { border-color: var(--accent); box-shadow: 0 0 0 3px var(--accent-soft); }
.card-body { padding: 1.1rem 1.2rem 1.15rem; display: flex; flex-direction: column; gap: .4rem; }
.card-body h3 { font-size: 1.05rem; font-weight: 650; }
.blurb { color: var(--muted); font-size: .93rem; }
.card-details { margin-top: .35rem; border-top: 1px solid var(--border); padding-top: .55rem; }
.card-details summary {
  cursor: pointer; list-style: none; font-size: .88rem; font-weight: 600; color: var(--accent);
  display: inline-flex; align-items: center; gap: .35rem; padding: .15rem 0; border-radius: 6px;
}
.card-details summary::-webkit-details-marker { display: none; }
.card-details summary::before {
  content: ""; width: .45rem; height: .45rem; border-right: 2px solid currentColor; border-bottom: 2px solid currentColor;
  transform: rotate(-45deg); transition: transform .15s; margin-right: .15rem;
}
.card-details[open] summary::before { transform: rotate(45deg); }
.details-body { padding-top: .65rem; display: flex; flex-direction: column; gap: .8rem; font-size: .92rem; color: var(--muted); }
.details-body .link-row { padding-top: 0; }
.tags { list-style: none; display: flex; flex-wrap: wrap; gap: .35rem; }
.tags li { font-size: .76rem; padding: .16rem .55rem; border-radius: 6px; background: var(--surface-2); color: var(--muted); border: 1px solid var(--border); }

/* ---------- publications ---------- */
.pub-list { list-style: none; display: flex; flex-direction: column; gap: 1rem; }
.pub {
  display: grid; grid-template-columns: 168px minmax(0, 1fr); gap: 1.4rem; align-items: start;
  padding: 1.2rem; background: var(--surface); border: 1px solid var(--border); border-radius: var(--radius);
}
.cover-thumb { border-radius: var(--radius-sm); }
.cover-thumb .cover-ph { padding: .5rem .65rem; }
.cover-thumb .cover-ph span { font-size: .62rem; }
.pub-body { display: flex; flex-direction: column; gap: .3rem; }
.pub-title { font-weight: 650; font-size: 1.05rem; line-height: 1.4; letter-spacing: -0.01em; }
.authors { color: var(--muted); font-size: .93rem; }
.authors strong { color: var(--text); font-weight: 650; }
.venue { font-size: .93rem; }
.note { font-size: .85rem; color: var(--faint); }
.pub-links { display: flex; flex-wrap: wrap; align-items: flex-start; gap: .4rem; margin-top: .35rem; }
.bracket {
  font-family: var(--mono); font-size: .78rem; font-weight: 500; text-transform: uppercase; letter-spacing: .02em;
  padding: .2rem .55rem; border-radius: 6px; border: 1px solid var(--border); color: var(--accent);
  text-decoration: none; background: var(--surface); cursor: pointer; list-style: none;
}
.bracket::before { content: "["; opacity: .55; }
.bracket::after { content: "]"; opacity: .55; }
.bracket:hover { border-color: var(--accent); background: var(--accent-soft); }
.abstract[open] { flex-basis: 100%; }
.abstract summary::-webkit-details-marker { display: none; }
.abstract[open] summary { background: var(--accent-soft); border-color: var(--accent); }
.abstract p {
  flex-basis: 100%; margin-top: .5rem; font-size: .9rem; color: var(--muted); line-height: 1.7;
  padding: .9rem 1rem; background: var(--surface-2); border-radius: var(--radius-sm);
}

/* ---------- experience ---------- */
.timeline { list-style: none; position: relative; }
.tl-item { display: grid; grid-template-columns: 190px minmax(0, 1fr); gap: 2rem; position: relative; padding-bottom: 2.25rem; }
.tl-item:last-child { padding-bottom: 0; }
.tl-body { position: relative; padding-left: 2rem; border-left: 1px solid var(--border); padding-bottom: .25rem; }
.tl-item:last-child .tl-body { border-left-color: transparent; }
.tl-body::before {
  content: ""; position: absolute; left: -6px; top: .45rem; width: 11px; height: 11px; border-radius: 50%;
  background: var(--surface); border: 2px solid var(--accent);
}
.tl-item:first-child .tl-body::before { background: var(--accent); box-shadow: 0 0 0 4px var(--accent-soft); }
.tl-when { display: flex; flex-direction: column; text-align: right; font-size: .88rem; color: var(--muted); padding-top: .1rem; font-variant-numeric: tabular-nums; }
.tl-loc { color: var(--faint); font-size: .82rem; }
.tl-body h3 { font-size: 1.12rem; font-weight: 650; }
.at { color: var(--accent); font-weight: 600; }
.team { color: var(--faint); font-size: .9rem; margin-top: .15rem; }
.bullets { margin-top: .6rem; padding-left: 1.1rem; color: var(--muted); font-size: .95rem; display: flex; flex-direction: column; gap: .3rem; }
.bullets li::marker { color: color-mix(in srgb, var(--accent) 60%, transparent); }
.exp-links { display: flex; flex-wrap: wrap; gap: .35rem 1.1rem; margin-top: .7rem; }
.text-link { display: inline-flex; align-items: center; gap: .35rem; font-size: .87rem; font-weight: 550; text-decoration: none; }
.text-link:hover span { text-decoration: underline; }

/* ---------- education ---------- */
.edu-layout { display: grid; grid-template-columns: minmax(0, 1.5fr) minmax(0, 1fr); gap: 1.75rem; align-items: start; }
.edu-list { list-style: none; display: grid; gap: 1rem; }
.edu-card { padding: 1.35rem 1.5rem; background: var(--surface); border: 1px solid var(--border); border-radius: var(--radius); }
.edu-years { font-size: .82rem; color: var(--faint); font-variant-numeric: tabular-nums; }
.edu-card h3 { font-size: 1.1rem; font-weight: 650; margin-top: .2rem; }
.edu-school { margin-top: .2rem; font-size: .95rem; color: var(--muted); }
.edu-detail { margin-top: .55rem; font-size: .9rem; color: var(--muted); }
.skills { padding: 1.35rem 1.5rem; background: var(--surface-2); border-radius: var(--radius); display: flex; flex-direction: column; gap: 1.1rem; }
.skill-group h3 { font-size: .78rem; font-weight: 600; letter-spacing: .06em; text-transform: uppercase; color: var(--faint); margin-bottom: .5rem; }
.skills .tags li { background: var(--surface); }

/* ---------- blog ---------- */
.posts { list-style: none; border-top: 1px solid var(--border); }
.post { padding: 1.25rem 0; border-bottom: 1px solid var(--border); }
.post .meta { color: var(--muted); font-size: .9rem; }
.post-title { font-size: 1.2rem; margin: .25rem 0 .4rem; }
.post-title a { color: var(--text); text-decoration: none; }
.post-title a:hover { color: var(--accent); text-decoration: underline; }
.post-summary { color: var(--muted); max-width: 70ch; }
.post .tags { margin-top: .6rem; }
.post-page { max-width: 46rem; }
.post-page h1 { font-size: clamp(1.7rem, 4vw, 2.4rem); line-height: 1.2; margin: .4rem 0 .6rem; }
.post-page > .meta { color: var(--muted); margin-bottom: .6rem; }
.prose { margin-top: 2rem; line-height: 1.75; }
.prose > * + * { margin-top: 1.1rem; }
.prose h2 { font-size: 1.5rem; margin-top: 2.6rem; }
.prose h3 { font-size: 1.2rem; margin-top: 2rem; }
.prose h4 { font-size: 1.05rem; margin-top: 1.6rem; }
.prose ul, .prose ol { padding-left: 1.4rem; }
.prose li + li { margin-top: .4rem; }
.prose img { width: 100%; height: auto; border-radius: 12px; border: 1px solid var(--border); margin-top: 1rem; }
.prose p:has(> img) + p > em:only-child { display: block; color: var(--muted); font-size: .9rem; margin-top: -.4rem; }
.prose blockquote { border-left: 3px solid var(--accent); padding: .2rem 0 .2rem 1rem; color: var(--muted); }
.prose hr { border: 0; border-top: 1px solid var(--border); margin: 2.5rem 0; }
.prose code { font-size: .88em; background: var(--surface-2); padding: .1em .35em; border-radius: 4px; }
.prose pre { overflow-x: auto; background: var(--surface-2); padding: 1rem; border-radius: 8px; }
.prose .math-display { overflow-x: auto; }
.prose .table-wrap { overflow-x: auto; }
.prose table { border-collapse: collapse; font-size: .9rem; min-width: 40rem; }
.prose th, .prose td { border: 1px solid var(--border); padding: .5rem .6rem; text-align: left; vertical-align: top; }
.prose th { background: var(--surface-2); }
.post-back { margin-top: 3rem; }

/* ---------- honors ---------- */
.honors { list-style: none; border-top: 1px solid var(--border); }
.honors li { display: grid; grid-template-columns: 7rem minmax(0, 1fr); gap: 1.25rem; padding: .95rem 0; border-bottom: 1px solid var(--border); }
.h-year { font-variant-numeric: tabular-nums; color: var(--faint); font-size: .9rem; padding-top: .05rem; }
.h-text { color: var(--text); }

/* ---------- footer ---------- */
.site-footer { border-top: 1px solid var(--border); padding-block: 2.5rem 3rem; background: var(--surface-2); }
.footer-inner { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 1.25rem; }
.footer-name { font-weight: 650; }
.footer-mail { display: inline-flex; align-items: center; gap: .45rem; color: var(--muted); font-size: .9rem; margin-top: .2rem; }
.social { list-style: none; display: flex; gap: .4rem; }
.social a {
  display: grid; place-items: center; width: 2.4rem; height: 2.4rem; border-radius: 50%;
  color: var(--muted); border: 1px solid var(--border); background: var(--surface);
}
.social a:hover { color: var(--accent); border-color: var(--accent); }
.updated { color: var(--faint); font-size: .85rem; width: 100%; }

/* ---------- responsive ---------- */
@media (max-width: 900px) {
  .hero { grid-template-columns: 1fr; grid-template-areas: "photo" "text" "chips"; gap: 2rem; }
  .hero-photo { justify-self: start; width: 132px; }
  .hero-photo::before { inset: -8px -8px 8px 8px; border-radius: 22px; }
  .hero-photo img { aspect-ratio: 1; border-radius: 20px; object-position: 50% 28%; }
  .feature-grid { grid-template-columns: 1fr; }
  .edu-layout { grid-template-columns: 1fr; }
}
@media (max-width: 680px) {
  .container { width: min(1120px, 100% - 2.25rem); }
  .brand { display: none; }
  .nav-inner { justify-content: flex-start; }
  .nav-links { margin-inline: -.5rem; mask-image: linear-gradient(90deg, #000 85%, transparent); -webkit-mask-image: linear-gradient(90deg, #000 85%, transparent); padding-right: 2rem; }
  .pub { grid-template-columns: 1fr; gap: 1rem; }
  .cover-thumb { display: none; }
  .tl-item { grid-template-columns: 1fr; gap: .3rem; padding-bottom: 0; }
  .tl-when { flex-direction: row; gap: .6rem; text-align: left; padding-left: 2rem; border-left: 1px solid var(--border); }
  .tl-item:first-child .tl-when { border-left-color: transparent; }
  .tl-body { padding-bottom: 2rem; }
  .tl-item:last-child .tl-body { padding-bottom: 0; }
  .honors li { grid-template-columns: 4.5rem minmax(0, 1fr); gap: .75rem; }
  .feature-body { padding: 1.15rem 1.2rem 1.25rem; }
}

@media (prefers-reduced-motion: reduce) {
  html { scroll-behavior: auto; }
  *, *::before, *::after { transition-duration: 0s !important; animation-duration: 0s !important; }
  .btn:hover, .feature-card article:hover { transform: none; }
}

@media print {
  .site-nav, .filters, .skip-link { display: none !important; }
  .section { border: 0; padding-block: 1.5rem; }
  details > *:not(summary) { display: block; }
}
"""


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("json_path", nargs="?", default=str(REPO / "_data" / "portfolio.json"),
                    help="portfolio JSON (default: _data/portfolio.json in the repo)")
    ap.add_argument("--out", default=str(REPO), help="output directory (default: the repo root)")
    args = ap.parse_args(argv)

    with open(args.json_path, encoding="utf-8") as fh:
        data = json.load(fh)
    out = Path(args.out)
    profile = data["profile"]
    files = {
        "index.html": render_home(data),
        "projects/index.html": render_projects_page(data),
        "blog/index.html": render_blog_page(data),
        **{f'blog/{p["slug"]}/index.html': render_post_page(data, p) for p in load_posts()},
        "404.html": render_404(data),
        "publications/index.html": render_redirect("/#publications", "Publications", profile),
        "cv/index.html": render_redirect("/#experience", "Experience", profile),
        CSS_PATH: CSS,
    }
    for rel, text in files.items():
        dest = out / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(text, encoding="utf-8")
        print(f"wrote {dest}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
