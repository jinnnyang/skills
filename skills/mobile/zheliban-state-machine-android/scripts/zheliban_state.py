"""Pure classifier for 浙里办 公积金余额 state machine."""
from __future__ import annotations
import json, re, sys
from dataclasses import dataclass, field
PKG="com.hanweb.android.zhejiang.activity"; APP="浙里办"
AMOUNT=re.compile(r"(\d{1,3}(?:,\d{3})*|\d+)\.\d{2}")

@dataclass
class StateResult:
    state: str; confidence: float; signals: list[str]=field(default_factory=list); action: str="observe"

def _has(t,*n):
    s="\n".join(t); return all(x in s for x in n)
def _any(t,*n):
    s="\n".join(t); return any(x in s for x in n)

def classify(obs):
    t=list(obs.get("texts") or [])+list(obs.get("nodes") or [])
    app=obs.get("app") or ""; pkg=obs.get("package") or ""
    if pkg and pkg!=PKG: return StateResult("S_NOT_RUNNING",.9,[pkg],"launch")
    if not pkg and APP not in app: return StateResult("S_NOT_RUNNING",.7,[app],"launch")
    if _any(t,"人脸验证","人脸识别验证","开始验证"): return StateResult("S_FACE_NOTICE",.9,["face"],"ask_user")
    if _has(t,"账户余额") and _any(t,"一般住房公积金","住房补贴"): return StateResult("S_HOUSINGFUND",.9,["公积金卡片"],"read_cards")
    if _any(t,"个人账户信息","住房公积金") and _any(t,"公积金查询","公积金提取"): return StateResult("S_GJJ",.85,["公积金页"],"tap_housingfund")
    if _any(t,"健康医保","社保","公积金"): return StateResult("S_HOME",.8,["浙里办首页"],"tap_gjj")
    return StateResult("S_UNKNOWN",0.0,["no marker"],"stop_and_screenshot")

def parse_balances(texts):
    out = {}
    for i, t in enumerate(texts):
        m = re.search(r"(\d{1,3}(?:,\d{3})*|\d+)(?:\.\d{2})?\s*元", t)
        if not m:
            continue
        v = float(m.group(0).replace(",", "").replace("元", "").strip())
        ctx = (texts[i - 1] if i else "") + " " + t
        if "一般住房公积金" in ctx:
            out["general"] = v
        elif "住房补贴" in ctx:
            out["housing_allowance"] = v
    return out


if __name__=="__main__":
    o=json.loads(open(sys.argv[1],encoding="utf-8").read())
    print(json.dumps(classify(o).__dict__,ensure_ascii=False,indent=2))
    print(json.dumps(parse_balances(o.get("texts",[])),ensure_ascii=False))
