import tempfile
import unittest
from pathlib import Path

from portal_settings import DEFAULT_VOTE_URL, load_vote_url, save_vote_url, validate_vote_url


class PortalSettingsTests(unittest.TestCase):
    def test_vote_link_is_saved_and_loaded(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "site_config.json"
            self.assertEqual(load_vote_url(path), DEFAULT_VOTE_URL)
            save_vote_url("  https://haveapick.com/poll?id=1  ", path)
            self.assertEqual(load_vote_url(path), "https://haveapick.com/poll?id=1")

    def test_invalid_vote_links_are_rejected(self):
        for value in ("", "javascript:alert(1)", "https://", "https://user:pass@example.com", "https://example.com/a b", "https://example.com:bad", None):
            with self.subTest(value=value), self.assertRaises(ValueError):
                validate_vote_url(value)


if __name__ == "__main__":
    unittest.main()
