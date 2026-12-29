#!/usr/bin/env python3
"""Build the static GitHub Pages site for recipe_data.

Copies the viewer, recipes/*.json and schema/*.json into an output directory
(default _site/) and writes catalog.json listing every recipe, so the viewer
can load recipes over HTTP without directory listing.
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OPTIONAL_FILES = ("recipe_viewer.html",)


class BuildError(Exception):
    pass


def load_recipes(recipes_dir: Path) -> list[dict]:
    entries: list[dict] = []
    seen_ids: dict[str, str] = {}
    for path in sorted(recipes_dir.glob("*.json")):
        slug = path.stem
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            raise BuildError(f"{path.name}: invalid JSON: {exc}") from exc
        if not isinstance(data, dict):
            raise BuildError(f"{path.name}: expected a JSON object")
        title = data.get("title")
        if not isinstance(title, str) or not title.strip():
            raise BuildError(f"{path.name}: missing title")
        if not isinstance(data.get("steps"), list):
            raise BuildError(f"{path.name}: missing steps array")
        rid = data.get("id")
        if rid:
            if rid in seen_ids:
                raise BuildError(f"{path.name}: duplicate id {rid} (also in {seen_ids[rid]})")
            seen_ids[rid] = path.name
        entries.append(
            {
                "slug": slug,
                "file": f"recipes/{path.name}",
                "title": title,
                "version": data.get("version"),
                "id": rid,
            }
        )
    if not entries:
        raise BuildError(f"no recipes found in {recipes_dir}")
    entries.sort(key=lambda e: (e["title"].lower(), e["slug"]))
    return entries


def build(out_dir: Path, root: Path = ROOT) -> int:
    root = root.resolve()
    out_dir = out_dir.resolve()
    if out_dir == root or out_dir in root.parents:
        raise BuildError(f"refusing to build into {out_dir}: it contains the repo")
    entries = load_recipes(root / "recipes")
    if not (root / "index.html").is_file():
        raise BuildError(f"missing {root / 'index.html'}")
    if not (root / "schema").is_dir():
        raise BuildError(f"missing {root / 'schema'}")
    if out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True)
    shutil.copy2(root / "index.html", out_dir / "index.html")
    for name in OPTIONAL_FILES:
        if (root / name).is_file():
            shutil.copy2(root / name, out_dir / name)
    shutil.copytree(root / "recipes", out_dir / "recipes")
    shutil.copytree(root / "schema", out_dir / "schema")
    (out_dir / ".nojekyll").write_text("", encoding="utf-8")
    catalog = {"title": "Recipe Viewer", "recipes": entries}
    (out_dir / "catalog.json").write_text(json.dumps(catalog, indent=2) + "\n", encoding="utf-8")
    return len(entries)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", default="_site", help="output directory (default: _site)")
    ap.add_argument("--root", default=str(ROOT), help="repo root (default: parent of scripts/)")
    args = ap.parse_args(argv)
    out = Path(args.out)
    if not out.is_absolute():
        out = Path.cwd() / out
    try:
        count = build(out, Path(args.root))
    except BuildError as exc:
        print(f"build_site: {exc}", file=sys.stderr)
        return 1
    print(f"Built site: {count} recipes -> {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
