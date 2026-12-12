import unittest
from jike_state import classify


class TestClassify(unittest.TestCase):
    def test_rate_limit_wins(self):
        r = classify({"url": "https://web.okjike.com/following", "notices": ["操作过于频繁"], "has_token": True})
        self.assertEqual(r.state, "rate_limit")

    def test_login_qr(self):
        r = classify({"url": "https://web.okjike.com/login?redirectURL=%2F", "has_qr_canvas": True})
        self.assertEqual(r.state, "login_qr")

    def test_login_expired(self):
        r = classify({"url": "https://web.okjike.com/login", "has_qr_canvas": True, "qr_expired": True})
        self.assertEqual(r.state, "login_expired")

    def test_collection(self):
        r = classify({"url": "https://web.okjike.com/u/x/collection", "has_token": True})
        self.assertEqual(r.state, "collection")

    def test_no_token_is_login_wall(self):
        r = classify({"url": "https://web.okjike.com/following", "has_token": False})
        self.assertEqual(r.state, "login_wall")

    def test_unknown_stops(self):
        r = classify({"url": "https://web.okjike.com/whatever", "has_token": True})
        self.assertEqual(r.state, "unknown")
        self.assertEqual(r.allowed, ())


if __name__ == "__main__":
    unittest.main()
