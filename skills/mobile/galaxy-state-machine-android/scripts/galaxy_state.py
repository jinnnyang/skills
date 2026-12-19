"""Pure classifier for 银河证券 Android state machine."""
from __future__ import annotations
import json, re, sys
from dataclasses import dataclass, field
PKG="com.galaxy.stock"; APP="银河证券"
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
    if _any(t,"检测到您正在","录制屏幕","屏幕共享"): return StateResult("S_RECORDING_BLOCK",.95,["recording"],"release")
    if _any(t,"登录","密码","指纹") and not _has(t,"人民币总资产"): return StateResult("S_LOGIN",.8,["login"],"handoff")
    if pkg and pkg!=PKG: return StateResult("S_NOT_RUNNING",.9,[pkg],"launch")
    if not pkg and APP not in app: return StateResult("S_NOT_RUNNING",.7,[app],"launch")
    if _has(t,"资金余额","证券市值"): return StateResult("S_PANORAMA",.9,["资产全景"],"read_all")
    if _has(t,"个人养老金资产","账户资产"): return StateResult("S_PENSION",.85,["养老金"],"read_pension")
    if _has(t,"人民币总资产") or _has(t,"普通交易账户"): return StateResult("S_HOME",.9,["总资产"],"tap_panorama")
    return StateResult("S_UNKNOWN",0.0,["no marker"],"stop_and_screenshot")

def parse_assets(texts):
    out={}
    lines=[x.replace(" ","") for x in texts]
    for i,l in enumerate(lines):
        m=AMOUNT.search(l)
        if not m: continue
        v=float(m.group(0).replace(",",""))
        ctx=" ".join(lines[max(0,i-1):i+1])
        if "人民币总资产" in ctx: out["total"]=v
        elif "资金余额" in ctx: out["cash"]=v
        elif "证券市值" in ctx: out["market_value"]=v
        elif "在途" in ctx: out["in_transit"]=v
        elif "负债" in ctx: out["liability"]=v
        elif "账户资产" in ctx: out["pension"]=v
    return out

if __name__=="__main__":
    o=json.loads(open(sys.argv[1],encoding="utf-8").read())
    print(json.dumps(classify(o).__dict__,ensure_ascii=False,indent=2))
    print(json.dumps(parse_assets(o.get("texts",[])),ensure_ascii=False))
