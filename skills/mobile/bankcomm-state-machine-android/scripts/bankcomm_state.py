"""Pure classifier for the 交通银行 Android state machine."""
from __future__ import annotations

import json
import re
import sys
from dataclasses import dataclass, field

PKG = "com.bankcomm.Bankcomm"
APP = "交通银行"
AMOUNT = re.compile(r"(\d{1,3}(?:,\d{3})*|\d+)\.\d{2}")


@dataclass
class StateResult:
    state: str
    confidence: float
    signals: list[str] = field(default_factory=list)
    action: str = "observe"


def _has(texts, *n): 
    s="\n".join(texts); return all(x in s for x in n)
def _any(texts, *n):
    s="\n".join(texts); return any(x in s for x in n)


def classify(obs: dict) -> StateResult:
    t = list(obs.get("texts") or []) + list(obs.get("nodes") or [])
    app, pkg = obs.get("app") or "", obs.get("package") or ""
    if _any(t, "检测到您正在", "录制屏幕", "屏幕共享"):
        return StateResult("S_RECORDING_BLOCK", .95, ["recording notice"], "release")
    if _any(t, "登录", "密码", "指纹", "刷脸") and not _has(t, "总资产"):
        return StateResult("S_LOGIN", .8, ["login"], "handoff")
    if _any(t, "风险测评已过期", "去测评"):
        return StateResult("S_MODAL", .85, ["risk dialog"], "dismiss_modal")
    if pkg and pkg != PKG:
        return StateResult("S_NOT_RUNNING", .9, [pkg], "launch")
    if not pkg and APP not in app:
        return StateResult("S_NOT_RUNNING", .7, [app], "launch")
    if _has(t, "待出账单") and _any(t, "可用额度", "可用消费额度"):
        return StateResult("S_CREDIT", .9, ["待出账单"], "read_credit")
    if _has(t, "资产分布") and _any(t, "存款"):
        return StateResult("S_ASSETS", .85, ["资产分布"], "read_assets")
    if _any(t, "信用卡资金户") and _any(t, "尾号", "0409"):
        return StateResult("S_ACCOUNTS", .85, ["账户查询"], "read_accounts")
    if _has(t, "总资产") and _any(t, "活期可用", "活期"):
        return StateResult("S_MINE", .8, ["总资产"], "read_total")
    if _any(t, "回标准版", "信用卡", "账单") and _any(t, "首页", "个人", "金融"):
        return StateResult("S_HOME", .75, ["home icons"], "tap_credit")
    return StateResult("S_UNKNOWN", 0.0, ["no marker"], "stop_and_screenshot")


def parse_balances(texts):
    out = {}
    lines = [t.replace(" ", "") for t in texts]
    for i, flat in enumerate(lines):
        m = AMOUNT.search(flat)
        if not m:
            continue
        v = float(m.group(0).replace(",", ""))
        if "待出账单" in flat:
            out["unbilled"] = v
        elif "可用额度" in flat or "可用消费额度" in flat:
            out["available_credit"] = v
        elif flat.startswith("总资产"):
            out["total"] = v
        elif "活期" in flat and "可用" in flat:
            out["demand"] = v
        elif "信用卡资金户" in flat:
            out["cc_fund"] = v
        else:
            prev = " ".join(lines[max(0, i - 2): i])
            if "待出账单" in prev:
                out["unbilled"] = v
            elif "可用额度" in prev or "可用消费额度" in prev:
                out["available_credit"] = v
    return out


if __name__ == "__main__":
    obs=json.loads(open(sys.argv[1],encoding="utf-8").read())
    print(json.dumps(classify(obs).__dict__, ensure_ascii=False, indent=2))
    print(json.dumps(parse_balances(obs.get("texts",[])), ensure_ascii=False))
