# Archived designs

These are alternative versions of the site, built in November 2026 from the same content (`_data/portfolio.json`).
They are kept for future use and are **not deployed**: `_scripts/assemble_site.sh` publishes only the V2 files.

| Folder | Design | How it's built |
|---|---|---|
| `v1-academic/` | Classic academic site on the **al-folio** Jekyll theme: about page, project pages by category, publications from BibTeX, CV page, news | Jekyll (Ruby). The Liquid templates read `site.data.portfolio`. |
| `v3-bold/` | Bold dark single page: gradients, a featured-work bento grid, timeline, and its own projects page | `python3 -I archive/v3-bold/build_v3.py`. See `v3-bold/README.md`. |

## Restoring V1 (al-folio) as the main site
1. Move the contents of `archive/v1-academic/` back to the repo root, including the dot-files and `assets/css`, `assets/js`, etc. Keep the root `_data/` and `assets/img`, `assets/pdf`.
2. Restore the Jekyll workflow: `mv archive/v1-academic/github-workflow-deploy.yml .github/workflows/deploy.yml`. That's the original 2021 workflow; for current runners use the updated one from git history, commit `CI: build PRs and upload the built site...`.
3. Remove the V2 output: `index.html`, `projects/`, `publications/`, `cv/`, `404.html`, `assets/css/style.css`.
4. Build with `bundle install && bundle exec jekyll build`.
5. Before publishing, note that `v1-academic/assets/pdf/MaryamHonariResume.pdf` (the 2021 resume) contains a phone number. It's excluded in `_config.yml`.
