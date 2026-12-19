import json, sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from galaxy_state import classify, parse_assets
FIX=Path(__file__).parent.parent/"fixtures"
def load(n): return json.loads((FIX/n).read_text(encoding="utf-8"))
def test_home(): assert classify(load("home.json")).state=="S_HOME"
def test_panorama_and_parse():
    o=load("panorama.json"); assert classify(o).state=="S_PANORAMA"
    a=parse_assets(o["texts"]); assert a["cash"]==2280.0 and a["market_value"]==9348.64
def test_pension(): assert classify(load("pension.json")).state=="S_PENSION"
def test_other_pkg(): assert classify({"app":"微信","package":"com.tencent.mm","texts":[]}).state=="S_NOT_RUNNING"
if __name__=="__main__":
    for n,f in sorted(globals().items()):
        if n.startswith("test_") and callable(f): f(); print("ok",n)
