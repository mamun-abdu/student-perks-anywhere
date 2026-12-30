import sys
import unittest
from email.message import Message
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import check_links  # noqa: E402
from check_links import Result  # noqa: E402


class LinkCheckTest(unittest.TestCase):
    def test_classification(self):
        for status in (200, 204, 301):
            self.assertEqual(check_links.classify(status), "ok")
        for status in (404, 410, "DNSError", "Invalid URL"):
            self.assertEqual(check_links.classify(status), "broken")
        for status in (401, 408, 500, 503, "TimeoutError", "SSLCertVerificationError"):
            self.assertEqual(check_links.classify(status), "unverified")

    @mock.patch("check_links.urllib.request.urlopen")
    def test_restricted_sites_are_unverified(self, urlopen):
        for url in (
            "https://www.adobe.com/education",
            "https://www.autodesk.com/students",
            "https://example.com/students",
        ):
            for status in (403, 429, 404):
                with self.subTest(url=url, status=status):
                    urlopen.side_effect = check_links.urllib.error.HTTPError(
                        url, status, "Error", Message(), None
                    )
                    result = check_links.request(url, "GET")
                    expected = "broken" if status == 404 else "unverified"
                    self.assertEqual(result, Result(status, expected))

    def test_collects_all_urls_and_shared_names(self):
        data = {
            "perks": [
                {
                    "name": "One",
                    "url": "https://example.com/a",
                    "sources": ["https://example.com/b"],
                },
                {"name": "Two", "url": "https://example.com/a"},
            ],
            "left_out": [{"name": "Three", "url": "https://example.com/c"}],
        }
        self.assertEqual(
            check_links.collect(data),
            {
                "https://example.com/a": ["One", "Two"],
                "https://example.com/b": ["One"],
                "https://example.com/c": ["Three"],
            },
        )

    @mock.patch("check_links.time.sleep")
    @mock.patch("check_links.request")
    def test_head_falls_back_to_get_and_retries(self, request, sleep):
        ok = Result(200, "ok")
        unavailable = Result(503, "broken")
        request.side_effect = [Result(405, "broken"), unavailable, ok]
        self.assertEqual(check_links.check("https://example.com"), ok)
        self.assertEqual([c.args[1] for c in request.call_args_list], ["HEAD", "GET", "GET"])
        sleep.assert_called_once()

        request.reset_mock(side_effect=True)
        request.return_value = ok
        self.assertEqual(check_links.check("https://example.com"), ok)
        request.assert_called_once_with("https://example.com", "HEAD")

    def test_summary_escapes_table_content(self):
        url = "https://example.com/missing"
        text = check_links.summarize({url: ["A | B <C>"]}, {url: Result(404, "broken")})
        self.assertIn("### Broken links", text)
        self.assertIn("A &#124; B &lt;C&gt;", text)
        self.assertIn(url, text)
        self.assertIn("| 404 |", text)


if __name__ == "__main__":
    unittest.main()
