import io
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from urllib.error import HTTPError, URLError

from scripts.update_repository_stars import fetch_star_count, update_page


class RepositoryStarsTests(unittest.TestCase):
    def make_page(self, source):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        page = Path(directory.name) / "index.html"
        page.write_text(source, encoding="utf-8")
        return page

    def test_updates_counts_without_changing_other_content(self):
        source = (
            '<p>★ <span data-repository-stars="brightest66/InfMasking" title="Stars">30</span></p>'
            '<span data-repository-stars="brightest66/HRIL">6</span>'
            '<time datetime="2026-11-30">November 30, 2026</time>'
        )
        page = self.make_page(source)
        with patch("scripts.update_repository_stars.fetch_star_count", side_effect=[1234, 7]):
            update_page(page, "test-token")
        self.assertEqual(
            page.read_text(encoding="utf-8"),
            source.replace('>30</span>', '>1,234</span>').replace('>6</span>', '>7</span>'),
        )

    def test_partial_api_failure_leaves_entire_page_unchanged(self):
        source = (
            '<span data-repository-stars="brightest66/InfMasking">30</span>'
            '<span data-repository-stars="brightest66/HRIL">6</span>'
        )
        page = self.make_page(source)
        with patch(
            "scripts.update_repository_stars.fetch_star_count",
            side_effect=[32, URLError("network unavailable")],
        ):
            with self.assertRaises(URLError):
                update_page(page, "test-token")
        self.assertEqual(page.read_text(encoding="utf-8"), source)

    def test_rejects_invalid_api_counts(self):
        for payload in [b'{}', b'{"stargazers_count": true}', b'{"stargazers_count": -1}']:
            with self.subTest(payload=payload):
                with patch("scripts.update_repository_stars.urlopen", return_value=io.BytesIO(payload)):
                    with self.assertRaises(ValueError):
                        fetch_star_count("brightest66/InfMasking", "test-token")

    def test_retries_transient_network_failure(self):
        with patch(
            "scripts.update_repository_stars.urlopen",
            side_effect=[URLError("temporary failure"), io.BytesIO(b'{"stargazers_count": 32}')],
        ) as request, patch("scripts.update_repository_stars.time.sleep"):
            self.assertEqual(fetch_star_count("brightest66/InfMasking", "test-token"), 32)
        self.assertEqual(request.call_count, 2)

    def test_rate_limit_fails_without_repeated_requests(self):
        error = HTTPError("https://api.github.com/repos/example/repo", 403, "Rate limited", {}, None)
        with patch("scripts.update_repository_stars.urlopen", side_effect=error) as request:
            with self.assertRaises(HTTPError):
                fetch_star_count("brightest66/InfMasking", "test-token")
        self.assertEqual(request.call_count, 1)

    def test_missing_star_elements_fails_the_build(self):
        page = self.make_page("<p>No repositories</p>")
        with self.assertRaises(ValueError):
            update_page(page, "test-token")


if __name__ == "__main__":
    unittest.main()
