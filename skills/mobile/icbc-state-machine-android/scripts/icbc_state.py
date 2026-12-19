"""Pure classifier for the 工商银行 Android state machine."""
from __future__ import annotations
import json, re, sys
from dataclasses import dataclass, field

PKG="com.icbc"; APP="工商银行"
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
    if _any(t,"检测到您正在","录制屏幕","屏幕共享"):
        return StateResult("S_RECORDING_BLOCK",.95,["recording"],"release")
    if _any(t,"登录","密码","指纹","刷脸") and not _has(t,"工银i豆"):
        return StateResult("S_LOGIN",.8,["login"],"handoff")
    if _any(t,"全旅程广告","去使用") and _any(t,"关闭"):
        return StateResult("S_MODAL",.8,["ad"],"dismiss_ad")
    if pkg and pkg!=PKG:
        return StateResult("S_NOT_RUNNING",.9,[pkg],"launch")
    if not pkg and APP not in app:
        return StateResult("S_NOT_RUNNING",.7,[app],"launch")
    if _has(t,"查询明细") and _any(t,"余额:"):
        return StateResult("S_STATEMENT",.9,["明细"],"read_statement")
    if _has(t,"人民币余额") and _any(t,"查询明细","转账汇款"):
        return StateResult("S_ACCOUNT_DETAIL",.85,["账户详情"],"tap_statement")
    if _has(t,"我的账户") and _any(t,"借记卡","点击查询"):
        return StateResult("S_ACCOUNTS",.9,["我的账户"],"read_accounts")
    if _has(t,"我的投资资产"):
        return StateResult("S_WEALTH",.85,["财富"],"read_wealth")
    if _has(t,"银行卡","工银i豆"):
        return StateResult("S_MINE",.85,["我的"],"tap_cards")
    if _any(t,"首页","信用卡","财富","生活","我的"):
        return StateResult("S_HOME",.6,["tabs"],"tap_mine")
    return StateResult("S_UNKNOWN",0.0,["no marker"],"stop_and_screenshot")

def parse_balances(texts):
    out={}
    lines=[x.replace(" ","") for x in texts]
    for i,l in enumerate(lines):
        m=AMOUNT.search(l)
        if not m: continue
        v=float(m.group(0).replace(",",""))
        ctx=" ".join(lines[max(0,i-1):i+1])
        if "人民币余额" in ctx:
            if "1651" in ctx or "Ⅰ类" in ctx: out["debit_1651"]=v
            elif "0926" in ctx or "社保" in ctx: out["social_0926"]=v
        elif "我的投资资产" in ctx: out["investments"]=v
        elif "银证转账" in ctx: out.setdefault("transfers",[]).append(-v if "负" in l else v)
    return out

if __name__=="__main__":
    o=json.loads(open(sys.argv[1],encoding="utf-8").read())
    print(json.dumps(classify(o).__dict__,ensure_ascii=False,indent=2))
    print(json.dumps(parse_balances(o.get("texts",[])),ensure_ascii=False))
