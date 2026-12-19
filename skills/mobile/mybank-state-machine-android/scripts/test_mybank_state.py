import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from mybank_state import classify, parse_balances

FIX = Path(__file__).parent.parent / "fixtures"


def load(name):
    return json.loads((FIX / name).read_text(encoding="utf-8"))


def test_home():
    assert classify(load("home.json")).state == "S_HOME"


def test_mine():
    assert classify(load("mine.json")).state == "S_MINE"


def test_assets_and_balances():
    obs = load("assets.json")
    assert classify(obs).state == "S_ASSETS"
    b = parse_balances(obs["texts"])
    assert b["total"] == 15966.02
    assert b["yulibao"] == 13006.54
    assert b["zhoulibao"] == 2959.48


def test_recording_block_wins():
    obs = {"app": "招商银行", "package": "cmb.pb",
           "texts": ["检测到您正在共享/录制屏幕", "请您关闭上述功能后继续使用"]}
    assert classify(obs).state == "S_RECORDING_BLOCK"


def test_other_package():
    obs = {"app": "支付宝", "package": "com.eg.android.AlipayGphone", "texts": []}
    assert classify(obs).state == "S_NOT_RUNNING"


def test_unknown():
    assert classify({"app": "网商银行", "package": "com.mybank.android.phone",
                     "texts": ["贷款", "理财"]}).state in {"S_UNKNOWN", "S_HOME"}


if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn()
            print("ok", name)
