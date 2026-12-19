import json, sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from icbc_state import classify, parse_balances
FIX=Path(__file__).parent.parent/"fixtures"
def load(n): return json.loads((FIX/n).read_text(encoding="utf-8"))
def test_mine(): assert classify(load("mine.json")).state=="S_MINE"
def test_accounts(): assert classify(load("accounts.json")).state=="S_ACCOUNTS"
def test_detail(): assert classify(load("detail.json")).state=="S_ACCOUNT_DETAIL"
def test_statement(): assert classify(load("statement.json")).state=="S_STATEMENT"
def test_parse():
    b=parse_balances(load("accounts.json")["texts"]); assert b["debit_1651"]==245.7
def test_modal():
    o={"app":"中国工商银行","package":"com.icbc","texts":["当前为全旅程广告","关闭","去使用"]}
    assert classify(o).state=="S_MODAL"
if __name__=="__main__":
    for n,f in sorted(globals().items()):
        if n.startswith("test_") and callable(f): f(); print("ok",n)
