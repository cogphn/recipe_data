#!/usr/bin/env python3
"""Validate recipe JSON files against schema/schema.json (JSON Schema 2020-12)."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from jsonschema import Draft202012Validator
from jsonschema.exceptions import SchemaError

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_SCHEMA = ROOT / "schema" / "schema.json"


def load_validator(schema_path: Path) -> Draft202012Validator:
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(schema)
    return Draft202012Validator(schema)


def validate_files(files: list[Path], validator: Draft202012Validator) -> list[str]:
    errors: list[str] = []
    for path in files:
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            errors.append(f"{path}: invalid JSON: {exc}")
            continue
        if not isinstance(data, dict):
            errors.append(f"{path}: expected a top-level JSON object")
            continue
        verrs = sorted(validator.iter_errors(data), key=lambda e: [str(p) for p in e.absolute_path])
        for err in verrs:
            loc = "/".join(str(p) for p in err.absolute_path) or "(root)"
            errors.append(f"{path}: {loc}: {err.message}")
    return errors


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("files", nargs="*", help="recipe JSON files (default: recipes/*.json)")
    ap.add_argument("--schema", default=str(DEFAULT_SCHEMA), help="JSON Schema file")
    args = ap.parse_args(argv)
    schema_path = Path(args.schema)
    try:
        validator = load_validator(schema_path)
    except (OSError, json.JSONDecodeError, SchemaError) as exc:
        print(f"validate_recipes: cannot load schema {schema_path}: {exc}", file=sys.stderr)
        return 2
    files = [Path(f) for f in args.files] if args.files else sorted((ROOT / "recipes").glob("*.json"))
    if not files:
        print("validate_recipes: no recipe files to validate", file=sys.stderr)
        return 2
    missing = [str(f) for f in files if not f.is_file()]
    if missing:
        print(f"validate_recipes: file not found: {', '.join(missing)}", file=sys.stderr)
        return 2
    errors = validate_files(files, validator)
    if errors:
        for line in errors:
            print(f"FAIL {line}")
        print(f"validate_recipes: {len(errors)} error(s) in {len(files)} file(s)", file=sys.stderr)
        return 1
    print(f"Validated {len(files)} recipe(s) against {schema_path}: OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
