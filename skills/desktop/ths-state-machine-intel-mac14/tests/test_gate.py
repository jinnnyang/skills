import sys
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import order_gate as g


def cfg(mode, **limits):
    base = {"mode": mode, "limits": {
        "max_order_value": 0,
        "max_daily_buy_value": 0,
        "max_orders_per_day": 0,
        "max_price_deviation_pct": 0,
        "allowed_codes": [],
        "trading_hours_only": False,
    }}
    base["limits"].update(limits)
    return base


class GateTests(unittest.TestCase):
    def setUp(self):
        self.form = {"action": "buy", "code": "600519", "name": "贵州茅台",
                     "price": "1502.01", "qty": "100", "amount": "150246",
                     "mode": "sim"}
        self.pv = g.make_preview(self.form)
        self.tmp = tempfile.TemporaryDirectory()
        self._audit = g.AUDIT
        self._receipts = g.RECEIPTS
        self._armed = g.ARMED
        g.AUDIT = Path(self.tmp.name) / "audit.jsonl"
        g.RECEIPTS = Path(self.tmp.name) / "receipts"
        g.ARMED = g.RECEIPTS / "armed.json"

    def tearDown(self):
        g.AUDIT = self._audit
        g.RECEIPTS = self._receipts
        g.ARMED = self._armed
        self.tmp.cleanup()

    def test_requires_phrase(self):
        with self.assertRaises(g.GateError):
            g.check_confirmation(self.pv, "下单吧")

    def test_requires_token(self):
        with self.assertRaises(g.GateError):
            g.check_confirmation(self.pv, "确认下单")

    def test_ok(self):
        self.assertTrue(g.check_confirmation(self.pv, f"确认下单 {self.pv['token']}"))

    def test_expired(self):
        with self.assertRaises(g.GateError):
            g.check_confirmation(self.pv, f"确认下单 {self.pv['token']}",
                                 now=self.pv["ts"] + 301)

    def test_simulate_bypasses(self):
        self.assertTrue(g.should_submit(self.pv, "", simulate=True))

    def test_fingerprint_normalizes_price(self):
        other = dict(self.form, price="1502.010")
        self.assertEqual(g.fingerprint(self.form), g.fingerprint(other))
        other["qty"] = "200"
        self.assertNotEqual(g.fingerprint(self.form), g.fingerprint(other))

    def test_form_changed(self):
        changed = dict(self.form, qty="200")
        with self.assertRaises(g.GateError):
            g.assert_form_unchanged(self.pv, changed)

    def test_read_mode_denies(self):
        self.assertEqual(g.authorize("buy", self.form, config=cfg("read"))["decision"],
                         "deny")
        self.assertEqual(g.authorize("cancel_buy", self.form, config=cfg("read"))["decision"],
                         "deny")

    def test_ask_mode(self):
        self.assertEqual(g.authorize("buy", self.form, config=cfg("ask"))["decision"],
                         "ask")
        self.assertEqual(g.authorize("sell", self.form, config=cfg("ask"))["decision"],
                         "ask")

    def test_buy_mode(self):
        c = cfg("buy")
        self.assertEqual(g.authorize("buy", self.form, config=c)["decision"], "allow")
        self.assertEqual(g.authorize("sell", self.form, config=c)["decision"], "ask")
        self.assertEqual(g.authorize("cancel_buy", self.form, config=c)["decision"], "allow")
        self.assertEqual(g.authorize("cancel_sell", self.form, config=c)["decision"], "ask")

    def test_sell_mode(self):
        c = cfg("sell")
        self.assertEqual(g.authorize("sell", self.form, config=c)["decision"], "allow")
        self.assertEqual(g.authorize("buy", self.form, config=c)["decision"], "ask")
        self.assertEqual(g.authorize("cancel_sell", self.form, config=c)["decision"], "allow")

    def test_cancel_sell_modes(self):
        self.assertEqual(g.authorize("cancel_sell", self.form, config=cfg("read"))["decision"],
                         "deny")
        self.assertEqual(g.authorize("cancel_sell", self.form, config=cfg("ask"))["decision"],
                         "ask")
        self.assertEqual(g.authorize("cancel_sell", self.form, config=cfg("buy"))["decision"],
                         "ask")
        self.assertEqual(g.authorize("cancel_sell", self.form, config=cfg("sell"))["decision"],
                         "allow")

    def test_yolo_mode(self):
        c = cfg("yolo")
        for action in ("buy", "sell", "cancel_buy", "cancel_sell"):
            self.assertEqual(g.authorize(action, self.form, config=c)["decision"],
                             "allow", action)

    def test_max_order_value(self):
        self.assertEqual(g.authorize("buy", self.form,
                                     config=cfg("buy", max_order_value=50))["decision"],
                         "deny")
        self.assertEqual(g.authorize("buy", self.form,
                                     config=cfg("buy", max_order_value=200000))["decision"],
                         "allow")

    def test_allowed_codes(self):
        c = cfg("buy", allowed_codes=["159813"])
        self.assertEqual(g.authorize("buy", self.form, config=c)["decision"], "deny")
        self.form["code"] = "159813"
        self.assertEqual(g.authorize("buy", self.form, config=c)["decision"], "allow")

    def test_trading_hours(self):
        c = cfg("buy", trading_hours_only=True)
        day = datetime(2026, 12, 9, 10, 0, tzinfo=ZoneInfo("Asia/Shanghai"))
        night = datetime(2026, 12, 9, 16, 0, tzinfo=ZoneInfo("Asia/Shanghai"))
        weekend = datetime(2026, 12, 12, 10, 0, tzinfo=ZoneInfo("Asia/Shanghai"))
        self.assertEqual(g.authorize("buy", self.form, config=c, now=day)["decision"],
                         "allow")
        self.assertEqual(g.authorize("buy", self.form, config=c, now=night)["decision"],
                         "deny")
        self.assertEqual(g.authorize("buy", self.form, config=c, now=weekend)["decision"],
                         "deny")

    def test_daily_order_cap(self):
        g.audit("submitted", "buy", self.form, {"decision": "allow", "mode": "buy"})
        c = cfg("buy", max_orders_per_day=1)
        self.assertEqual(g.authorize("buy", self.form, config=c)["decision"], "deny")

    def test_daily_buy_value(self):
        g.audit("submitted", "buy", self.form, {"decision": "allow", "mode": "buy"})
        c = cfg("buy", max_daily_buy_value=100000)
        self.assertEqual(g.authorize("buy", self.form, config=c)["decision"], "deny")

    def test_price_deviation(self):
        c = cfg("buy", max_price_deviation_pct=1.0)
        self.assertEqual(g.authorize("buy", self.form, config=c,
                                     quote_price="1502.01")["decision"], "allow")
        self.assertEqual(g.authorize("buy", self.form, config=c,
                                     quote_price="1400")["decision"], "deny")

    def test_arm_cycle(self):
        g.arm("order", "tok", action="buy", mode="yolo",
              code="159813", qty="100", price="0.570")
        data = g.armed()
        self.assertEqual(data["kind"], "order")
        self.assertEqual(data["action"], "buy")
        self.assertEqual(data["mode"], "yolo")
        self.assertEqual(data["code"], "159813")
        self.assertEqual(data["qty"], "100")
        self.assertTrue(g.check_armed("order"))
        self.assertFalse(g.check_armed("cancel"))
        g.clear_armed()
        self.assertFalse(g.check_armed("order"))


if __name__ == "__main__":
    unittest.main()
