import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_site


def recipe(title, rid, steps=None):
    return {"id": rid, "version": "1.0.0", "title": title, "steps": steps or []}


class BuildSiteTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        self.root = self.tmp / "repo"
        (self.root / "recipes").mkdir(parents=True)
        (self.root / "schema").mkdir()
        (self.root / "index.html").write_text("<!doctype html><title>viewer</title>", encoding="utf-8")
        (self.root / "recipe_viewer.html").write_text("redirect stub", encoding="utf-8")
        (self.root / "schema" / "schema.json").write_text("{}", encoding="utf-8")
        self.out = self.tmp / "site"

    def tearDown(self):
        self._tmp.cleanup()

    def write_recipe(self, name, body):
        (self.root / "recipes" / name).write_text(json.dumps(body), encoding="utf-8")

    def test_copies_static_files(self):
        self.write_recipe("apple_pie.json", recipe("Apple Pie", "id-1"))
        build_site.build(self.out, self.root)
        self.assertTrue((self.out / "index.html").read_text().startswith("<!doctype html>"))
        self.assertEqual((self.out / "recipe_viewer.html").read_text(), "redirect stub")
        self.assertTrue((self.out / "schema" / "schema.json").is_file())
        self.assertTrue((self.out / "recipes" / "apple_pie.json").is_file())
        self.assertEqual((self.out / ".nojekyll").read_text(), "")

    def test_catalog_sorted_by_title(self):
        self.write_recipe("zebra.json", recipe("Zebra Cake", "id-1"))
        self.write_recipe("apple.json", recipe("Apple Pie", "id-2"))
        count = build_site.build(self.out, self.root)
        self.assertEqual(count, 2)
        cat = json.loads((self.out / "catalog.json").read_text())
        self.assertEqual([e["title"] for e in cat["recipes"]], ["Apple Pie", "Zebra Cake"])

    def test_catalog_entry_fields(self):
        self.write_recipe("apple_pie.json", recipe("Apple Pie", "id-1"))
        build_site.build(self.out, self.root)
        cat = json.loads((self.out / "catalog.json").read_text())
        self.assertEqual(
            cat["recipes"][0],
            {
                "slug": "apple_pie",
                "file": "recipes/apple_pie.json",
                "title": "Apple Pie",
                "version": "1.0.0",
                "id": "id-1",
            },
        )

    def test_invalid_json_fails(self):
        (self.root / "recipes" / "broken.json").write_text("{nope", encoding="utf-8")
        with self.assertRaises(build_site.BuildError) as cm:
            build_site.build(self.out, self.root)
        self.assertIn("broken.json", str(cm.exception))

    def test_missing_title_fails(self):
        self.write_recipe("apple_pie.json", {"id": "id-1", "steps": []})
        with self.assertRaises(build_site.BuildError) as cm:
            build_site.build(self.out, self.root)
        self.assertIn("missing title", str(cm.exception))

    def test_duplicate_id_fails(self):
        self.write_recipe("a.json", recipe("A", "same-id"))
        self.write_recipe("b.json", recipe("B", "same-id"))
        with self.assertRaises(build_site.BuildError) as cm:
            build_site.build(self.out, self.root)
        self.assertIn("duplicate id", str(cm.exception))

    def test_empty_recipes_dir_fails(self):
        with self.assertRaises(build_site.BuildError) as cm:
            build_site.build(self.out, self.root)
        self.assertIn("no recipes", str(cm.exception))

    def test_existing_out_dir_is_replaced(self):
        self.write_recipe("a.json", recipe("A", "id-1"))
        self.out.mkdir()
        (self.out / "stale.html").write_text("old", encoding="utf-8")
        build_site.build(self.out, self.root)
        self.assertFalse((self.out / "stale.html").exists())

    def test_main_returns_1_on_error(self):
        (self.root / "recipes" / "broken.json").write_text("{nope", encoding="utf-8")
        rc = build_site.main(["--root", str(self.root), "--out", str(self.out)])
        self.assertEqual(rc, 1)


if __name__ == "__main__":
    unittest.main()
