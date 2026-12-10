import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import permissions


class PermissionTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "config.json"

    def tearDown(self):
        self.tmp.cleanup()

    def test_default_is_ask(self):
        self.assertEqual(permissions.load(self.path)["mode"], "ask")

    def test_mode_aliases(self):
        self.assertEqual(permissions.normalize_mode("all"), "yolo")
        self.assertEqual(permissions.normalize_mode("readonly"), "read")
        with self.assertRaises(ValueError):
            permissions.normalize_mode("trade")

    def test_set_mode_roundtrip(self):
        permissions.set_mode("buy", self.path)
        self.assertEqual(permissions.load(self.path)["mode"], "buy")
        self.assertEqual(self.path.stat().st_mode & 0o777, 0o600)

    def test_set_limits(self):
        cfg = permissions.set_limit("allowed_codes", "159813,600519", self.path)
        self.assertEqual(cfg["limits"]["allowed_codes"], ["159813", "600519"])
        cfg = permissions.set_limit("max_orders_per_day", "3", self.path)
        self.assertEqual(cfg["limits"]["max_orders_per_day"], 3)
        cfg = permissions.set_limit("trading_hours_only", "false", self.path)
        self.assertFalse(cfg["limits"]["trading_hours_only"])

    def test_rejects_bad_limit(self):
        with self.assertRaises(ValueError):
            permissions.set_limit("allowed_codes", "abc", self.path)
        with self.assertRaises(ValueError):
            permissions.set_limit("max_order_value", "-1", self.path)
        with self.assertRaises(ValueError):
            permissions.set_limit("unknown", "1", self.path)


if __name__ == "__main__":
    unittest.main()
