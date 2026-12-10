import sys
import unittest
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import screen_ocr
import ths_state
import uiloc

FIX = ROOT / "fixtures"


def table_entries(name):
    png = FIX / name
    a = uiloc.anchor(uiloc.read_gray(png))
    box = (a["cx"] + 55, a["cy"] + 300, a["cx"] + 1115, a["cy"] + 500)
    crop = Image.open(png).crop(box)
    crop = crop.resize((crop.width * 2, crop.height * 2), Image.LANCZOS)
    cp = FIX / "_test_table.png"
    crop.save(cp)
    return screen_ocr.recognize(cp)


class RowTests(unittest.TestCase):
    def test_cancel_buttons(self):
        img = uiloc.read_gray(FIX / "entrust.png")
        for name in ("cancel_buy", "cancel_sell"):
            hit = uiloc.find(img, name)
            self.assertIsNotNone(hit, name)
            self.assertGreater(hit["score"], 0.9, name)

    def test_orders(self):
        rows = ths_state.parse_orders(table_entries("entrust_buy.png"))
        self.assertEqual(len(rows), 1)
        r = rows[0]
        self.assertEqual(r["code"], "600977")
        self.assertEqual(r["name"], "中国电影")
        self.assertEqual(r["operation"], "买入")
        self.assertEqual(r["status"], "未成交")
        self.assertEqual(r["qty"], "100")
        self.assertTrue(r["price"].startswith("15.0"))

    def test_account(self):
        png = FIX / "positions_real.png"
        a = uiloc.anchor(uiloc.read_gray(png))
        box = (a["cx"] + 15, a["cy"] + 15, a["cx"] + 212, a["cy"] + 225)
        crop = Image.open(png).crop(box)
        crop = crop.resize((crop.width * 2, crop.height * 2), Image.LANCZOS)
        cp = FIX / "_test_account.png"
        crop.save(cp)
        acc = ths_state.read_account(screen_ocr.recognize(cp))
        self.assertEqual(acc["总资产"], "10737.00")
        self.assertEqual(acc["总市值"], "8957.00")
        self.assertEqual(acc["资金余额"], "1780.00")

    def test_positions(self):
        rows = ths_state.parse_positions(table_entries("positions_real.png"))
        codes = {r["code"] for r in rows}
        self.assertIn("600269", codes)
        self.assertIn("600977", codes)
        names = {r["name"] for r in rows}
        self.assertIn("中国电影", names)
        self.assertTrue(all(r["numbers"] for r in rows))


    def test_orders_live_status(self):
        entries = screen_ocr.recognize(str(FIX / "order_entrust_159813.png"))
        rows = ths_state.parse_orders(entries)
        self.assertEqual(len(rows), 1)
        r = rows[0]
        self.assertEqual(r["code"], "159813")
        self.assertEqual(r["name"], "芯片")
        self.assertEqual(r["status"], "已报")
        self.assertEqual(r["qty"], "100")
        self.assertEqual(r["price"], "0.570")
        self.assertEqual(r["fill_price"], "0.000")
        self.assertEqual(r["contract"], "5819")
        self.assertIsNone(r["cancel_qty"])

    def test_text_parser_missing_cancel(self):
        text = "20261209 10:56:46 159813 芯片 买入 已报 100 0.570 0.000 5819"
        r = ths_state._parse_order_text(text)
        self.assertEqual(r["qty"], "100")
        self.assertEqual(r["price"], "0.570")
        self.assertEqual(r["fill_price"], "0.000")
        self.assertEqual(r["contract"], "5819")
        self.assertIsNone(r["cancel_qty"])

    def test_columns_keep_cancel_and_contract(self):
        def e(text, x, y, w):
            return {"text": text, "x": x, "y": y, "w": w, "h": 24, "conf": 1}

        headers = [
            e("委托日期", 374, 81, 91), e("委托时间", 534, 81, 91),
            e("证券代码", 694, 80, 91), e("证券名称", 854, 81, 91),
            e("操作", 1028, 81, 73), e("备注", 1219, 81, 45),
            e("委托数量", 1393, 80, 96), e("撤销数量", 1594, 81, 91),
            e("委托价格", 1777, 81, 91), e("成交价格", 1936, 80, 91),
            e("合同编号", 2092, 81, 91),
        ]
        data = [
            e("20261209", 370, 135, 127), e("10:56:46", 539, 135, 118),
            e("159813", 721, 136, 96), e("芯片", 822, 131, 59),
            e("买入", 986, 131, 59), e("已撤", 1146, 131, 54),
            e("100", 1484, 135, 50), e("100", 1660, 135, 40),
            e("0.570", 1823, 135, 73), e("0.000 5819", 1978, 135, 137),
        ]
        rows = ths_state.parse_orders(headers + data)
        self.assertEqual(len(rows), 1)
        r = rows[0]
        self.assertEqual(r["status"], "已撤")
        self.assertEqual(r["qty"], "100")
        self.assertEqual(r["cancel_qty"], "100")
        self.assertEqual(r["price"], "0.570")
        self.assertEqual(r["fill_price"], "0.000")
        self.assertEqual(r["contract"], "5819")


class GuardTests(unittest.TestCase):
    def test_read_orders_wrong_tab_raises(self):
        import ths_actions as A
        from unittest import mock

        fake = ths_state.StateResult(ths_state.POSITION, 0.95)
        with mock.patch.object(A, "state", return_value=fake):
            with self.assertRaises(RuntimeError) as cm:
                A.read_orders()
        self.assertIn("expected S_ENTRUST", str(cm.exception))

    def test_read_orders_switches_tab(self):
        import ths_actions as A
        from unittest import mock

        states = [ths_state.StateResult(ths_state.POSITION, 0.95),
                  ths_state.StateResult(ths_state.ENTRUST, 0.95)]
        with mock.patch.object(A, "state", side_effect=states), \
                mock.patch.object(A, "open_tab") as ot, \
                mock.patch.object(A.time, "sleep"), \
                mock.patch.object(A, "_table_ocr", return_value=[]):
            A.read_orders(switch=True)
        ot.assert_called_once_with("tab_entrust")

    def test_not_foreground_state(self):
        import ths_actions as A
        from unittest import mock

        win = [{"app_name": "同花顺", "is_focused": False}]
        with mock.patch.object(A.ths, "windows", return_value=win):
            with self.assertRaises(A.NotForeground):
                A.ensure_foreground()
            st = A.state()
        self.assertEqual(st.state, ths_state.NOT_FOREGROUND)

    def test_ax_ready_and_press(self):
        import ths_actions as A
        from unittest import mock

        with mock.patch.object(A, "_run_thsclick", return_value=("true", 0)):
            self.assertTrue(A.ax_ready())
        with mock.patch.object(A, "_run_thsclick", return_value=("false", 0)):
            self.assertFalse(A.ax_ready())

        with mock.patch.object(
                A, "_run_thsclick",
                return_value=("role=AXButton titles= actions=AXPress\npress=0", 0)):
            A.ax_press(1303, 408, pid=14197)
        with mock.patch.object(
                A, "_run_thsclick",
                return_value=("ax_error -25211 trusted=false", 0)):
            with self.assertRaises(RuntimeError):
                A.ax_press(1303, 408, pid=14197)


if __name__ == "__main__":
    unittest.main()
