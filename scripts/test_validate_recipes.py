import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import validate_recipes

TINY_SCHEMA = {
    "$schema": "https://json-schema.org/draft/2020-12/schema",
    "type": "object",
    "required": ["title", "steps"],
    "properties": {
        "title": {"type": "string", "minLength": 1},
        "steps": {
            "type": "array",
            "items": {
                "type": "object",
                "required": ["verb"],
                "properties": {"verb": {"type": "string", "enum": ["fold", "bake"]}},
                "additionalProperties": False,
            },
        },
    },
    "additionalProperties": False,
}


class ValidateRecipesTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        self.schema = self.tmp / "schema.json"
        self.schema.write_text(json.dumps(TINY_SCHEMA), encoding="utf-8")

    def tearDown(self):
        self._tmp.cleanup()

    def write(self, name, body):
        path = self.tmp / name
        path.write_text(body if isinstance(body, str) else json.dumps(body), encoding="utf-8")
        return path

    def run_cli(self, *files):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            rc = validate_recipes.main(["--schema", str(self.schema)] + [str(f) for f in files])
        return rc, out.getvalue(), err.getvalue()

    def test_valid_recipe_passes(self):
        path = self.write("ok.json", {"title": "A", "steps": [{"verb": "fold"}]})
        rc, out, _ = self.run_cli(path)
        self.assertEqual(rc, 0)
        self.assertIn("Validated 1 recipe(s)", out)

    def test_missing_required_field_fails(self):
        path = self.write("bad.json", {"steps": []})
        rc, out, err = self.run_cli(path)
        self.assertEqual(rc, 1)
        self.assertIn("bad.json: (root): 'title' is a required property", out)
        self.assertIn("1 error(s) in 1 file(s)", err)

    def test_nested_error_reports_path(self):
        path = self.write("bad.json", {"title": "A", "steps": [{"verb": "teleport"}]})
        rc, out, _ = self.run_cli(path)
        self.assertEqual(rc, 1)
        self.assertIn("bad.json: steps/0/verb:", out)

    def test_additional_property_fails(self):
        path = self.write("bad.json", {"title": "A", "steps": [], "extra": 1})
        rc, out, _ = self.run_cli(path)
        self.assertEqual(rc, 1)
        self.assertIn("Additional properties are not allowed", out)

    def test_invalid_json_fails(self):
        path = self.write("bad.json", "{nope")
        rc, out, _ = self.run_cli(path)
        self.assertEqual(rc, 1)
        self.assertIn("bad.json: invalid JSON", out)

    def test_missing_file_returns_2(self):
        rc, _, err = self.run_cli(self.tmp / "nope.json")
        self.assertEqual(rc, 2)
        self.assertIn("file not found", err)

    def test_bad_schema_returns_2(self):
        self.schema.write_text("{nope", encoding="utf-8")
        path = self.write("ok.json", {"title": "A", "steps": []})
        rc, _, err = self.run_cli(path)
        self.assertEqual(rc, 2)
        self.assertIn("cannot load schema", err)

    def test_every_repo_recipe_validates(self):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            rc = validate_recipes.main([])
        self.assertEqual(rc, 0, out.getvalue() + err.getvalue())

    def test_schema_json_matches_v14(self):
        root = Path(__file__).resolve().parent.parent
        self.assertEqual(
            (root / "schema" / "schema.json").read_bytes(),
            (root / "schema" / "schema.v1.4.json").read_bytes(),
        )

    def test_range_temperature_and_new_verbs_allowed(self):
        root = Path(__file__).resolve().parent.parent
        path = self.write(
            "range.json",
            {
                "id": "00000000-0000-4000-8000-000000000000",
                "title": "Range test",
                "yield": {"quantity": 1, "unit": "serving"},
                "timing": {"total_duration": "PT1M"},
                "ingredients": [{"id": "ing_1", "name": "Test", "raw_text": "1 test"}],
                "steps": [
                    {
                        "id": "st_1",
                        "order": 1,
                        "phase": "cook",
                        "instruction": "Check the temperature.",
                        "actions": [
                            {"verb": "check_temperature", "temperature": {"min_value": 130, "max_value": 135, "unit": "F"}},
                            {"verb": "drizzle"},
                        ],
                    }
                ],
            },
        )
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            rc = validate_recipes.main(["--schema", str(root / "schema" / "schema.json"), str(path)])
        self.assertEqual(rc, 0, out.getvalue() + err.getvalue())


if __name__ == "__main__":
    unittest.main()
