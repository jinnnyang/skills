"""Pure classifier for the 网商银行 Android state machine.

No I/O, no sleeps. Observation in, state out.
Observation shape:
    {"app": "网商银行", "package": "com.mybank.android.phone",
     "texts": ["...", ...], "nodes": ["...", ...]}

Run: python mybank_state.py fixtures/home.json
"""
from __future__ import annotations

import json
import re
import sys
from dataclasses import dataclass, field

PKG = "com.mybank.android.phone"
APP = "网商银行"

AMOUNT = re.compile(r"(\d{1,3}(?:,\d{3})*|\d+)\.\d{2}")

LOGIN_MARKERS = ("登录", "密码", "指纹", "刷脸")
MODAL_MARKERS = ("知道了", "以后再说", "关闭")
BLOCK_MARKERS = ("检测到您正在", "录制屏幕", "屏幕共享")


@dataclass
class StateResult:
    state: str
    confidence: float
    signals: list[str] = field(default_factory=list)
    action: str = "observe"


def _has(texts: list[str], *needles: str) -> bool:
    joined = "\n".join(texts)
    return all(n in joined for n in needles)


def _any(texts: list[str], *needles: str) -> bool:
    joined = "\n".join(texts)
    return any(n in joined for n in needles)


def classify(obs: dict) -> StateResult:
    texts = list(obs.get("texts") or []) + list(obs.get("nodes") or [])
    app = obs.get("app") or ""
    pkg = obs.get("package") or ""

    if _any(texts, *BLOCK_MARKERS):
        return StateResult("S_RECORDING_BLOCK", 0.95, ["recording notice"], "release")
    if _any(texts, *LOGIN_MARKERS) and not _has(texts, "总资产"):
        return StateResult("S_LOGIN", 0.8, ["login markers"], "handoff")
    if _any(texts, *MODAL_MARKERS) and not _has(texts, "资产分布"):
        return StateResult("S_MODAL", 0.6, ["modal markers"], "dismiss_modal")
    if pkg and pkg != PKG:
        return StateResult("S_NOT_RUNNING", 0.9, [f"package={pkg}"], "launch")
    if not pkg and APP not in app:
        return StateResult("S_NOT_RUNNING", 0.7, [f"app={app}"], "launch")
    if _has(texts, "资产分布") and _any(texts, "余利宝", "周利宝"):
        return StateResult("S_ASSETS", 0.9, ["资产分布"], "read_balances")
    if _any(texts, "我的资产") or _has(texts, "总资产", "我的"):
        return StateResult("S_MINE" if _any(texts, "资产总览", "我的福利") else "S_HOME",
                           0.8, ["总资产"], "tap_mine")
    if _any(texts, "我的福利", "我的账单", "资产总览"):
        return StateResult("S_MINE", 0.75, ["mine markers"], "tap_assets")
    if _has(texts, "总资产") and _any(texts, "贷款", "理财", "转账"):
        return StateResult("S_HOME", 0.8, ["home tabs"], "tap_mine")
    return StateResult("S_UNKNOWN", 0.0, ["no marker matched"], "stop_and_screenshot")


def parse_balances(texts: list[str]) -> dict[str, float]:
    out: dict[str, float] = {}
    for t in texts:
        flat = t.replace(" ", "")
        m = AMOUNT.search(flat)
        if not m:
            continue
        val = float(m.group(0).replace(",", ""))
        if flat.startswith("我的资产"):
            out["total"] = val
        elif flat.startswith("余利宝"):
            out["yulibao"] = val
        elif flat.startswith("周利宝"):
            out["zhoulibao"] = val
        elif "昨日收益" in flat:
            out["yesterday_yield"] = val
    return out


if __name__ == "__main__":
    path = sys.argv[1]
    obs = json.loads(open(path, encoding="utf-8").read())
    res = classify(obs)
    print(json.dumps(res.__dict__, ensure_ascii=False, indent=2))
    print(json.dumps(parse_balances(obs.get("texts", [])), ensure_ascii=False))
