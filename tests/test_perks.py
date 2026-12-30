import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock
from urllib.parse import parse_qs, urlparse

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import perks  # noqa: E402


class DataTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = perks.load()

    def test_ids_are_url_safe(self):
        for p in self.data["perks"]:
            self.assertRegex(p["id"], r"^[a-z0-9-]+$")

    def test_every_section_has_entries_and_images(self):
        used = {p["section"] for p in self.data["perks"]}
        for s in self.data["sections"]:
            self.assertIn(s["id"], used)
            self.assertTrue((perks.SHARE / f"{s['id']}.png").exists())
            self.assertTrue((perks.SHARE / "og" / f"{s['id']}.png").exists())

    def test_rankings_are_unique(self):
        for field in ("top", "myth"):
            rows = self.data["perks"] if field == "top" else self.data["myths"]
            ranks = [r[field] for r in rows if field in r]
            self.assertEqual(len(ranks), len(set(ranks)))
        for p in self.data["perks"]:
            self.assertEqual("top" in p, "top_reason" in p)

    def test_left_out_entries_are_complete(self):
        for x in self.data["left_out"]:
            self.assertTrue(x["name"] and x["why"])
            self.assertTrue(x["url"].startswith("https://"))

    def test_invalid_entry_is_rejected(self):
        raw = json.loads(perks.DATA.read_text(encoding="utf-8"))
        raw["perks"][0]["price"] = "cheap"
        with tempfile.TemporaryDirectory() as tmp:
            bad = Path(tmp) / "perks.json"
            bad.write_text(json.dumps(raw), encoding="utf-8")
            with mock.patch.object(perks, "DATA", bad), self.assertRaises(SystemExit):
                perks.load()


class GeneratorTest(unittest.TestCase):
    def test_markdown_helpers(self):
        self.assertEqual(perks.slug("AI, data and ML"), "ai-data-and-ml")
        self.assertEqual(perks.sentence("$5 off"), "\\$5 off.")
        self.assertEqual(
            perks.fill("a<!-- x:start -->old<!-- x:end -->b", "x", "new"),
            "a<!-- x:start -->\n\nnew\n\n<!-- x:end -->b",
        )

    def test_suggest_url_prefills_category(self):
        q = parse_qs(urlparse(perks.suggest_url("Security")).query)
        self.assertEqual(q["template"], ["suggest.yml"])
        self.assertIn("Security", q["details"][0])

    def test_site_pages(self):
        data = perks.load()
        with (
            tempfile.TemporaryDirectory() as tmp,
            mock.patch.object(perks, "OUT", Path(tmp) / "out"),
        ):
            with contextlib.redirect_stdout(io.StringIO()):
                perks.site()
            for path in ["", "myths"] + [s["id"] for s in data["sections"]]:
                page = (perks.OUT / path / "index.html").read_text(encoding="utf-8")
                url = perks.HOME + (f"{path}/" if path else "")
                self.assertIn(f'<meta property="og:url" content="{url}">', page)
            self.assertEqual(
                page.count("<li hidden "), sum(p["section"] != path for p in data["perks"])
            )

    def test_counts_follow_data(self):
        data = perks.load()
        removed = next(p for p in data["perks"] if "top" in p)
        data["perks"].remove(removed)
        picks = sum("top" in p for p in data["perks"])
        word = "pick that suits" if picks == 1 else "picks that suit"
        self.assertIn(f"{picks} {word} most students.", perks.render(data))
        self.assertIn(f"all {len(data['perks'])} entries", perks.summary(data))
        with (
            tempfile.TemporaryDirectory() as tmp,
            mock.patch.object(perks, "OUT", Path(tmp) / "out"),
            mock.patch.object(perks, "load", return_value=data),
        ):
            with contextlib.redirect_stdout(io.StringIO()):
                perks.site()
            page = (perks.OUT / "index.html").read_text(encoding="utf-8")
            prefix = f"{len(data['perks'])} student perks in {len(data['sections'])} categories"
            for attr in [
                'name="description"',
                'property="og:description"',
                'name="twitter:description"',
            ]:
                self.assertIn(f'<meta {attr} content="{prefix}', page)


if __name__ == "__main__":
    unittest.main()
