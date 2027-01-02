import copy
import json
import sys
import unittest
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import check_links  # noqa: E402
import validate  # noqa: E402


class ValidateTest(unittest.TestCase):
    def setUp(self):
        self.data = json.loads(validate.DATA.read_text(encoding="utf-8"))
        self.first = self.data["perks"][0]

    def assert_error(self, message):
        errors = validate.validate(self.data)
        self.assertTrue(any(message in e for e in errors), errors)

    def test_repository_data_is_valid(self):
        self.assertEqual(validate.validate(self.data), [])

    def test_required_fields_and_schema(self):
        del self.first["last_verified"]
        self.assert_error("missing last_verified")
        self.first["last_verified"] = "unverified"
        self.first["extra"] = "value"
        self.assert_error("unknown field extra")
        self.first["get"] = 12
        self.first["proof_types"] = "email"
        self.assert_error("get must be a non-empty string")
        self.assert_error("proof_types must be a non-empty list")

    def test_dates(self):
        for value in ("2026-12-30", "2024-02-29", "unverified"):
            self.first["last_verified"] = value
            self.assertEqual(validate.validate(self.data), [])
        for value in ("2026-02-29", "2026-2-01", "20261230", "Dec 2026", "2026-12-30T00:00:00"):
            with self.subTest(value=value):
                self.first["last_verified"] = value
                self.assert_error("last_verified must be YYYY-MM-DD")

    def test_duplicate_names_and_urls(self):
        other = copy.deepcopy(self.first)
        other["id"] = "another-entry"
        other["name"] = "  " + self.first["name"].upper() + " "
        original = self.first["url"]
        other["url"] = original + "#offer"
        self.data["perks"].append(other)
        self.assert_error("duplicate name")
        self.assert_error("duplicate url")

    def test_github_pack_duplicate_offer_is_rejected(self):
        pack = [p for p in self.data["perks"] if p["url"] == validate.GITHUB_PACK]
        self.assertGreater(len(pack), 1)
        pack[1]["get"] = pack[0]["get"]
        self.assert_error("duplicate url")

    def test_malformed_data(self):
        self.assertTrue(validate.validate([]))
        self.data["perks"].append("entry")
        self.assert_error("entry must be an object")
        self.first["section"] = ["dev"]
        self.first["url"] = "https://example.com:bad/"
        self.assert_error("section must be a non-empty string")
        self.assert_error("url must be https")

    def test_stamp_only_http_200(self):
        entries = copy.deepcopy(self.data["perks"][:5])
        statuses = (200, 204, 403, 404, "TimeoutError")
        results = {}
        for i, (p, status) in enumerate(zip(entries, statuses, strict=True)):
            p["url"] = f"https://example.com/{i}"
            results[p["url"]] = check_links.Result(status, check_links.classify(status))
        check_links.stamp({"perks": entries}, results)
        self.assertEqual(
            [p["last_verified"] for p in entries],
            [date.today().isoformat()] + ["unverified"] * 4,
        )


if __name__ == "__main__":
    unittest.main()
