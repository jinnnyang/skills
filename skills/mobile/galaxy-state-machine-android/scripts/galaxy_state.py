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
    if pkg and pkg!=PKG: return StateResult("S_NOT_RUNNING",.9,[pkg],"launch")
    if not pkg and APP not in app: return StateResult("S_NOT_RUNNING",.7,[app],"launch")
    if _has(t,"资金余额","证券市值"): return StateResult("S_PANORAMA",.9,["资产全景"],"read_all")
    if _has(t,"人民币总资产"): return StateResult("S_HOME",.9,["总资产"],"tap_panorama")
    if _has(t,"个人养老金资产","账户资产"): return StateResult("S_PENSION",.85,["养老金"],"read_pension")
    if _has(t,"普通交易登录") or (_has(t,"交易密码","验证码") and not _has(t,"人民币总资产")):
        return StateResult("S_LOGIN_CODE",.9,["普通交易登录"],"handoff")
    if _any(t,"全民理财狂欢节","立即申购","预约打新","今日共发行新股1只"):
        return StateResult("S_MODAL",.9,["modal"],"dismiss_modal")
    if _any(t,"登录","密码","指纹"): return StateResult("S_LOGIN",.8,["login"],"handoff")
    if _has(t,"普通交易账户"): return StateResult("S_HOME",.85,["普通交易账户"],"tap_panorama")
    return StateResult("S_UNKNOWN",0.0,["no marker"],"stop_and_screenshot")

def _parse_amt(s):
    for m in AMOUNT.finditer(s):
        end=m.end()
        if s[end:end+1]=="%":
            continue
        return float(m.group(0).replace(",",""))
    return None

def parse_assets(texts):
    out={}
    lines=[str(x).replace(" ","") for x in texts]
    labels={"total":"人民币总资产","cash":"资金余额","market_value":"证券市值",
            "in_transit":"在途资产","liability":"负债金额","pension":"账户资产"}
    # 1) Same-token "label, amount" or "label amount" forms.
    for key,label in labels.items():
        for l in lines:
            if label not in l: continue
            before,after=l.split(label,1)
            v=_parse_amt(after)
            if v is None: v=_parse_amt(before)
            if v is not None: out[key]=v; break
    # 2) Detail grid puts the amount immediately before/after the label token.
    for key,label in labels.items():
        if key in out: continue
        idxs=[i for i,l in enumerate(lines) if label in l]
        if not idxs: continue
        i=idxs[-1]
        for j in (i+1,i-1,i+2,i-2):
            if 0<=j<len(lines) and "%" not in lines[j]:
                v=_parse_amt(lines[j])
                if v is not None: out[key]=v; break
    return out

if __name__=="__main__":
    o=json.loads(open(sys.argv[1],encoding="utf-8").read())
    print(json.dumps(classify(o).__dict__,ensure_ascii=False,indent=2))
    print(json.dumps(parse_assets(o.get("texts",[])),ensure_ascii=False))
