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


def classify(name):
    png = FIX / name
    img = uiloc.read_gray(png)
    vis = {"dialog": bool(uiloc.dialog_kind(img)),
           "warning": bool(uiloc.warning(img)),
           "tab": uiloc.selected_tab(img)}
    return ths_state.classify(screen_ocr.recognize(png), vis)


def form(name):
    png = FIX / name
    a = uiloc.anchor(uiloc.read_gray(png))
    box = (a["cx"] + 215, a["cy"] + 35, a["cx"] + 410, a["cy"] + 265)
    crop = Image.open(png).crop(box)
    crop = crop.resize((crop.width * 2, crop.height * 2), Image.LANCZOS)
    cp = FIX / "_test_form.png"
    crop.save(cp)
    return ths_state.read_form(screen_ocr.recognize(cp))


class StateTests(unittest.TestCase):
    def test_preview_page(self):
        st = classify("trade_preview.png")
        self.assertEqual(st.state, ths_state.POSITION)
        self.assertEqual(st.signals["mode"], "sim")

    def test_confirm_buy(self):
        self.assertEqual(classify("confirm_buy.png").state, ths_state.CONFIRM_BUY)

    def test_confirm_cancel(self):
        self.assertEqual(classify("confirm_cancel.png").state, ths_state.CONFIRM_CANCEL)

    def test_layout_mismatch(self):
        st = ths_state.classify([{"text": "持仓"}], {"layout_error": "residual 12px"})
        self.assertEqual(st.state, ths_state.MISMATCH)

    def test_warning_balance(self):
        self.assertEqual(classify("warning_balance.png").state, ths_state.WARNING)

    def test_entrust_tab(self):
        self.assertEqual(classify("entrust.png").state, ths_state.ENTRUST)

    def test_form_fields(self):
        f = form("trade_preview.png")
        self.assertEqual(f["code"], "600519")
        self.assertEqual(f["qty"], "100")
        self.assertTrue(f["price"].startswith("1502"))
        self.assertIsNotNone(f["name"])

    def test_form_action_buy(self):
        self.assertEqual(form("trade_preview.png")["action"], "buy")

    def test_form_action_sell(self):
        entries = [{"text": "确定卖出", "conf": 1, "x": 0, "y": 0, "w": 64, "h": 20}]
        self.assertEqual(ths_state.read_form(entries)["action"], "sell")


if __name__ == "__main__":
    unittest.main()
