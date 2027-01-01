# Maryam Honari personal site

Live at **https://maryamhonari.github.io/**

A static, dependency-free site (plain HTML/CSS, a little vanilla JS), generated from one content file.

## Layout

| Path | What it is |
|---|---|
| `_data/portfolio.json` | **All content**: profile, projects, publications, experience, education, honors, news. Use `**text**` in the summary for bold. |
| `_scripts/build_v2.py` | Generator. Writes `index.html`, `projects/`, `404.html`, the `publications/` and `cv/` redirects, and `assets/css/style.css`. |
| `_scripts/assemble_site.sh` | Copies only the publishable files into `public/`. CI uses it for previews and deploys. |
| `_posts/<slug>/index.md` | Blog posts (Markdown with front matter: title, date, description, tags, `math: true`). Published at `blog/<slug>/`; put the post's images in `blog/<slug>/images/`. Building posts needs `pip install markdown`. |
| `assets/img/projects/` | One 1200×675 cover per project (sources in `CREDITS.md`) |
| `assets/pdf/` | CV and paper PDFs |
| `archive/` | Earlier designs kept for possible reuse (not deployed). See `archive/README.md`. |

## Editing

```bash
# 1. edit _data/portfolio.json (or replace an image or PDF)
# 2. regenerate the pages
python3 -I _scripts/build_v2.py
# 3. preview from the repo root
python3 -m http.server 8000   # then open http://localhost:8000/
# 4. commit everything, including the generated HTML, and push
```

## Deploying

`.github/workflows/deploy.yml`:
- **Pull requests:** the site is assembled and uploaded as the `site-preview` artifact.
- **Pushes to `master`:** the assembled site is published to the `gh-pages` branch, which GitHub Pages serves.

Generated HTML is committed, so CI does not need Python, Ruby or Jekyll.
