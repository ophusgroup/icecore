# icecore documentation site

Source of https://ophusgroup.github.io/icecore/, built with [MyST](https://mystmd.org) and deployed by `.github/workflows/docs.yml` on every push to `main` that touches `docs/`.

## Build locally

MyST runs from a uv virtual environment (git-ignored). It needs node 20 or newer on the path.

```bash
cd docs
uv venv .venv --python 3.12
uv pip install --python .venv/bin/python mystmd==1.11.0 matplotlib pillow
source .venv/bin/activate
myst build                           # fetches the theme
python3 scripts/patch_theme.py       # flat search in the top bar, open sidebar groups
myst start                           # local site with hot reload
BASE_URL=/icecore myst build --html --strict   # what the deployment builds
```

mystmd and the theme are pinned, because book-theme v2 changed the bundle that `patch_theme.py` edits. The patch works on the downloaded theme in `_build/templates`, so run it again whenever `_build` is cleared.

## Figures

Nothing in `assets/figures/` is edited by hand. Two scripts make all of it:

```bash
.venv/bin/python scripts/sync_figures.py --deck <folder with the topic folders of the talk>
.venv/bin/python scripts/make_figures.py
```

`sync_figures.py` copies, resizes and compresses the talk figures; its table `FIGURES` maps each source to its name on the site. `make_figures.py` draws the charts and trade-off tables from the JSON files in `talk/`. After a figure changes, rerun both, check `git diff --stat`, and read the numbers in the text of the pages that show it.

## Conventions

- Errors are *% of the shot noise of one tilt*, never a bare percent. Bands are 20 Å shapes, 7 Å helices, and 3 Å side chains.
- An error either differs in every particle and averages out, or is the same in every particle and stays in the average.
- Raw images come before their difference images.
- Labels *estimate*, *not tested*, and *not measured* stay wherever the source has them.
- Times are for one NVIDIA L40S GPU and 32 CPU threads.
- Every symbol is defined where it appears.
- Every reference in `references.bib` has a DOI that resolves.
