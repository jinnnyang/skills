import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from bankcomm_state import classify, parse_balances
FIX = Path(__file__).parent.parent / "fixtures"
def load(n): return json.loads((FIX/n).read_text(encoding="utf-8"))
def test_mine(): assert classify(load("mine.json")).state == "S_MINE"
def test_accounts(): assert classify(load("accounts.json")).state == "S_ACCOUNTS"
def test_credit_and_parse():
    o=load("credit.json"); assert classify(o).state=="S_CREDIT"
    b=parse_balances(o["texts"]); assert b["unbilled"]==3814.34 and b["available_credit"]==24110.98
def test_modal(): assert classify({"app":"交通银行","package":"com.bankcomm.Bankcomm","texts":["您的风险测评已过期","取消","去测评"]}).state=="S_MODAL"
def test_other_pkg(): assert classify({"app":"微信","package":"com.tencent.mm","texts":[]}).state=="S_NOT_RUNNING"
if __name__ == "__main__":
    for n,f in sorted(globals().items()):
        if n.startswith("test_") and callable(f): f(); print("ok", n)
