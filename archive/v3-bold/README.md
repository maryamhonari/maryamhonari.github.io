# V3 "Bold" (archived)

A dark single-page portfolio (`index.html`) with an all-projects page (`projects/index.html`).
It was the third design candidate in the 2026 refresh and is kept here for future use; the live
site is V2. Every file except this README and `build_v3.py` is generated. Edit the generator,
not the output.

## Rebuild

From the repo root (stdlib Python only, no dependencies):

```sh
python3 -I archive/v3-bold/build_v3.py            # reads _data/portfolio.json, writes into archive/v3-bold/
python3 -m http.server 8000                       # then open http://127.0.0.1:8000/archive/v3-bold/
```

Options: a positional path to another portfolio JSON, `--out DIR`, and `--updated "Month YYYY"`
for the footer date.

## Restore as the main site

Asset links are relative to the repo root. Their depth comes from `SITE_PATH` near the top of
`build_v3.py`, currently `"archive/v3-bold/"`, which gives `../../assets/...` on the main page and
`../../../assets/...` on the projects page. Canonical and og URLs use the same value.

- **At the site root:** set `SITE_PATH = ""` and run `python3 -I archive/v3-bold/build_v3.py --out .`
  (move the generator back to `_scripts/` if you like). This overwrites the root `index.html`,
  `projects/index.html`, `style.css` and `main.js`, so remove or move the current site first.
- **At a subfolder** such as `/v3/`: set `SITE_PATH = "v3/"` and run with `--out v3`.

The `--out` directory and `SITE_PATH` must point at the same place, or the relative asset paths break.
