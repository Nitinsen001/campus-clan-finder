import json
import stat
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from admin_auth import hash_password, load_admin_config, save_admin_config, verify_password


class AdminAuthTests(unittest.TestCase):
    def test_cloud_credentials_are_loaded_without_a_local_file(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "admin_config.json"
            with patch.dict("os.environ", {"ADMIN_USERNAME": "jatin", "ADMIN_PASSWORD_HASH": hash_password("a private cloud password")}):
                config = load_admin_config(path)
                self.assertEqual(config["username"], "jatin")
                self.assertTrue(verify_password("a private cloud password", config["password_hash"]))

    def test_setup_and_login(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "admin_config.json"
            self.assertIsNone(load_admin_config(path))
            with self.assertRaises(ValueError):
                save_admin_config("admin", "short", path)
            self.assertFalse(path.exists())

            save_admin_config("admin", "ninechars", path)
            self.assertTrue(verify_password("ninechars", load_admin_config(path)["password_hash"]))

            save_admin_config("admin", "a long private password", path)
            config = load_admin_config(path)
            self.assertEqual(config["username"], "admin")
            self.assertTrue(verify_password("a long private password", config["password_hash"]))
            self.assertFalse(verify_password("wrong password", config["password_hash"]))
            self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o600)

            old_hash = config["password_hash"]
            save_admin_config("admin", "a second private password", path)
            self.assertFalse(verify_password("a long private password", load_admin_config(path)["password_hash"]))
            self.assertNotEqual(old_hash, load_admin_config(path)["password_hash"])

    def test_legacy_hash_is_disabled(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "admin_config.json"
            path.write_text(json.dumps({"username": "admin", "password_hash": "a" * 64}))
            self.assertIsNone(load_admin_config(path))
            self.assertFalse(verify_password("anything", "a" * 64))


if __name__ == "__main__":
    unittest.main()
