# Recipe Data

A research project which attempts to answer the question: "Can recipes be documented online without ads and the author's life story?" 


This repo contains structured, machine-readable recipes (JSON, schema v1.4) plus a single-file
browser viewer for them.


Live site: **https://cogphn.github.io/recipe_data/** — the viewer loads every recipe in
`recipes/` and supports shareable links such as
`https://cogphn.github.io/recipe_data/?recipe=apple_pie`.

## Repository layout

| Path | What it is |
| --- | --- |
| `recipes/*.json` | One recipe per file. The filename stem is the recipe's URL slug (`apple_pie.json` → `?recipe=apple_pie`). |
| `schema/schema.json` | JSON Schema (draft 2020-12), current version (v1.4). |
| `schema/schema.v1.4.json` | Versioned copy of `schema.json` — the two files are byte-identical. |
| `schema/schema.v1.3.json` | Frozen previous schema version (v1.3), kept for reference. |
| `index.html` | The recipe viewer — one self-contained HTML file (CSS + JS inline, no build step or dependencies). |
| `recipe_viewer.html` | Redirect stub for the viewer's former filename. |
| `scripts/build_site.py` | Builds the static Pages site into `_site/`: copies the viewer, recipes and schema, and generates `catalog.json`. |
| `scripts/test_build_site.py` | Unit tests for the build script. |
| `scripts/validate_recipes.py` | Validates recipe files against `schema/schema.json`; run by the pipeline. |
| `scripts/test_validate_recipes.py` | Unit tests for the validator. |
| `requirements-dev.txt` | Dev/CI dependency: `jsonschema` (validator and its tests). |
| `.github/workflows/pages.yml` | Tests the build and deploys `_site/` to GitHub Pages on every push to `main`. |

## Viewer

Served from the repo site (or open `index.html` directly from disk — it works offline):

- Loads all recipes from `catalog.json` when served over HTTP; falls back to an embedded
  sample recipe and the file picker when opened via `file://` or if the catalog is missing.
- Tabs per recipe: **Timeline**, **Steps**, **Ingredients**, **Combination flow**,
  **Equipment**, **JSON** (the recipe exactly as stored).
- **?recipe=<slug>** deep links; changing the recipe dropdown updates the URL.
- **Open JSON…** or drag-and-drop `.json` files anywhere on the page to load additional
  recipes (not persisted; loaded into the current tab only).
- Dark theme, responsive, print stylesheet included.

## Adding a recipe

1. Drop a new file in `recipes/<slug>.json` (lowercase snake_case; the stem becomes the slug).
2. Each file must be a JSON object with a non-empty `title`, a `steps` array, and ideally a
   unique `id` (UUID) and `version`. The build fails loudly on invalid JSON, missing
   title/steps, duplicate `id`s, or an empty `recipes/` directory.
3. New and modified recipes are validated against `schema/schema.json` on push — the pipeline
   fails and the site does not deploy if validation fails.
4. Commit and push to `main` — the catalog rebuilds automatically and the site redeploys.

## Tests and validation

```bash
python3 -m pip install -r requirements-dev.txt
python3 scripts/validate_recipes.py
python3 -m unittest discover -s scripts -v
```

`validate_recipes.py` checks every `recipes/*.json` against `schema/schema.json` (or pass
explicit file paths: `python3 scripts/validate_recipes.py recipes/foo.json`). Exit codes:
0 valid, 1 validation errors, 2 usage/schema/file errors.

Expected: `Validated <N> recipe(s) ...: OK`, then `Ran 19 tests` … `OK`.
Local system Python may lack `pip`; with `uv` installed:
`uv run --no-project --with jsonschema==4.26.0 python scripts/validate_recipes.py`.

## Deployment

GitHub Pages is deployed from GitHub Actions (Settings → Pages → Build and deployment →
Source: **GitHub Actions**). The workflow validates the recipes against the schema, runs the
tests, builds `_site/`, and publishes it with `actions/deploy-pages`. The generated
`catalog.json` is never committed.

If you prefer not to use Actions, you can instead deploy from the `main` branch root
(Pages source "Deploy from a branch"): commit `catalog.json` and `.nojekyll` to the repo
root, and remember to regenerate `catalog.json` with `scripts/build_site.py` whenever
recipes change.
