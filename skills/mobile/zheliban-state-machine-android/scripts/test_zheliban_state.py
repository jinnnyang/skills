import json, sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from zheliban_state import classify, parse_balances
FIX=Path(__file__).parent.parent/"fixtures"
def load(n): return json.loads((FIX/n).read_text(encoding="utf-8"))
def test_home(): assert classify(load("home.json")).state=="S_HOME"
def test_gjj(): assert classify(load("gjj.json")).state=="S_GJJ"
def test_housing_and_parse():
    o=load("housing.json"); assert classify(o).state=="S_HOUSINGFUND"
    assert classify(load("housing2.json")).state=="S_HOUSINGFUND"
    assert parse_balances(["39401.58元"])=={}
    assert parse_balances(["一般住房公积金","39401.58元"])["general"]==39401.58
def test_face():
    assert classify({"app":"浙里办","package":"com.hanweb.android.zhejiang.activity","texts":["人脸验证","当前业务需要人脸识别验证","开始验证"]}).state=="S_FACE_NOTICE"
def test_other_pkg(): assert classify({"app":"微信","package":"com.tencent.mm","texts":[]}).state=="S_NOT_RUNNING"
if __name__=="__main__":
    for n,f in sorted(globals().items()):
        if n.startswith("test_") and callable(f): f(); print("ok",n)
