"""State classifier and form reader for 同花顺.

Page states come from the selected table tab (image matching) and dialogs from
the dialog buttons (image matching). OCR text only disambiguates buy vs cancel
and reads the form. Unknown means stop.
"""
import re
from dataclasses import dataclass, field

LOGIN = "S_LOGIN"
CONFIRM_BUY = "S_CONFIRM_BUY"
CONFIRM_CANCEL = "S_CONFIRM_CANCEL"
DIALOG = "S_DIALOG"
WARNING = "S_WARNING"
POSITION = "S_POSITION"
ENTRUST = "S_ENTRUST"
DEAL = "S_DEAL"
FUNDS = "S_FUNDS"
UNKNOWN = "S_UNKNOWN"
MISMATCH = "S_LAYOUT_MISMATCH"
NOT_FOREGROUND = "S_NOT_FOREGROUND"

TAB_STATE = {"tab_hold": POSITION, "tab_entrust": ENTRUST,
             "tab_deal": DEAL, "tab_funds": FUNDS}


@dataclass
class StateResult:
    state: str
    confidence: float
    signals: dict = field(default_factory=dict)
    form: dict = field(default_factory=dict)


def classify(entries, visual=None):
    joined = " | ".join(e["text"] for e in entries)
    mode = ("sim" if "模拟练习" in joined
            else "real" if "银河证券" in joined else "unknown")

    def res(state, conf, sig=None):
        s = {"mode": mode}
        s.update(sig or {})
        return StateResult(state, conf, s)

    if visual and visual.get("layout_error"):
        return res(MISMATCH, 0.0, {"error": visual["layout_error"]})

    if visual and visual.get("warning"):
        return res(WARNING, 0.95, {"warning": joined[:120]})

    if visual and visual.get("dialog"):
        if any(k in joined for k in ("撤单", "撤销", "撒单", "撤消")):
            return res(CONFIRM_CANCEL, 0.95, {"dialog": "cancel"})
        if ("买入委托" in joined or "卖出委托" in joined
                or ("委托价格" in joined and ("买入数量" in joined or "卖出数量" in joined))):
            return res(CONFIRM_BUY, 0.95, {"dialog": "order"})
        return res(DIALOG, 0.6, {"dialog": "unknown"})

    if visual and visual.get("tab"):
        return res(TAB_STATE[visual["tab"]], 0.95, {"tab": visual["tab"]})

    if "密码登录" in joined or "短信登录" in joined:
        return res(LOGIN, 0.9)
    if "委托时间" in joined and "委托数量" in joined:
        return res(ENTRUST, 0.8)
    if "成交日期" in joined and "成交均价" in joined:
        return res(DEAL, 0.8)
    if "发生金额" in joined:
        return res(FUNDS, 0.8)
    if "确定买入" in joined or "确定卖出" in joined:
        return res(POSITION, 0.5, {"note": "form only, tab unknown"})
    return res(UNKNOWN, 0.0, {"text": joined[:300]})


def _value_near(entries, key, pattern):
    keys = [e for e in entries if e["text"].strip().startswith(key)]
    for k in keys:
        m = re.search(pattern, k["text"])
        if m:
            return m.group(1)
    for k in keys:
        cands = [e for e in entries
                 if e["x"] > k["x"] + k["w"] - 4 and abs(e["y"] - k["y"]) < 12]
        for c in sorted(cands, key=lambda e: e["x"]):
            m = re.search(pattern, c["text"])
            if m:
                return m.group(1)
    return None


def read_form(entries):
    """Parse the trade form from an OCR of the form region (2x upscale)."""
    form = {"code": None, "name": None, "price": None, "qty": None,
            "amount": None, "buyable": None}
    form["code"] = _value_near(entries, "代码", r"(\d{6})")
    form["price"] = _value_near(entries, "价格", r"(\d+(?:\.\d+)?)")
    raw_qty = _value_near(entries, "数量", r"(\d+[a-zA-Z]?)")
    form["qty"] = raw_qty
    form["amount"] = _value_near(entries, "参考金额", r"(\d+(?:\.\d+)?)")
    form["buyable"] = _value_near(entries, "可买", r"(\d+)")
    form["sellable"] = _value_near(entries, "可卖", r"(\d+)")
    # OCR often reads a trailing 0 as a/g/o. 10a -> 100.
    if form["qty"] and form["qty"][-1:].isalpha():
        form["qty"] = form["qty"][:-1] + "0"
    # cross-check against amount/price: quantity is a multiple of 100
    try:
        est = round(float(form["amount"]) / float(form["price"]) / 100) * 100
        if est > 0 and (not form["qty"] or int(form["qty"]) % 100 != 0):
            form["qty"] = str(est)
    except (TypeError, ValueError, ZeroDivisionError):
        pass
    code_e = next((e for e in entries if form["code"] and form["code"] in e["text"]), None)
    price_e = next((e for e in entries if "价格" in e["text"]), None)
    if code_e and price_e:
        for e in entries:
            if code_e["y"] + 4 < e["y"] < price_e["y"] - 2:
                if re.fullmatch(r"[\u4e00-\u9fa5A-Za-z]{2,8}", e["text"].strip()):
                    form["name"] = e["text"].strip()
                    break
    joined = " | ".join(e["text"] for e in entries)
    form["action"] = ("sell" if "确定卖出" in joined
                      else "buy" if "确定买入" in joined else None)
    return form


def read_quote(entries):
    """Parse name / code / last price / change% from the quote header."""
    joined = " | ".join(e["text"] for e in entries)
    out = {"code": None, "name": None, "price": None, "change_pct": None}
    m = re.search(r"(\d{6})", joined)
    if m:
        out["code"] = m.group(1)
    m = re.search(r"([+-]?\d+(?:\.\d+)?)%", joined)
    if m:
        out["change_pct"] = m.group(1)
    if out["code"]:
        after = joined.split(out["code"], 1)[1]
        m = re.search(r"(\d+\.\d{2})", after)
        if m:
            out["price"] = m.group(1)
        before = joined.split(out["code"], 1)[0]
        for part in reversed(before.replace("|", " ").split()):
            if re.fullmatch(r"[\u4e00-\u9fa5A-Za-z]{2,8}", part):
                out["name"] = part
                break
    return out


def _rows(entries, tol=8):
    rows, cur, last_y = [], [], None
    for e in sorted(entries, key=lambda x: (x["y"], x["x"])):
        if last_y is not None and abs(e["y"] - last_y) > tol:
            if cur:
                rows.append(sorted(cur, key=lambda x: x["x"]))
            cur = []
        cur.append(e)
        last_y = e["y"]
    if cur:
        rows.append(sorted(cur, key=lambda x: x["x"]))
    return rows


ORDER_STATUSES = ("部分成交", "已报待撤", "已成交", "未成交", "已撤单",
                  "部成", "已报", "已撤", "废单", "已成")

ORDER_HEADER_ALIASES = {
    "date": ("委托日期",),
    "time": ("委托时间",),
    "code": ("证券代码",),
    "name": ("证券名称",),
    "op": ("操作",),
    "status": ("备注", "甾注"),
    "qty": ("委托数量",),
    "cancel": ("撤销数量",),
    "price": ("委托价格",),
    "fill": ("成交价格",),
    "contract": ("合同编号", "合"),
}


def _header_columns(rows):
    """Locate 委托 columns from the header row; return [(name, x_center)]."""
    for row in rows:
        cols = {}
        for e in row:
            t = e["text"].strip()
            for name, aliases in ORDER_HEADER_ALIASES.items():
                if name in cols:
                    continue
                if any(t == a or t.startswith(a) for a in aliases):
                    cols[name] = e["x"] + e["w"] / 2
        if len(cols) >= 5:
            return sorted(cols.items(), key=lambda kv: kv[1])
    return None


def _row_tokens(row):
    """Split a row into tokens with an estimated x center for each token."""
    out = []
    for e in row:
        parts = e["text"].strip().split()
        total = sum(len(p) for p in parts) or 1
        pos = 0
        for p in parts:
            out.append((e["x"] + e["w"] * ((pos + len(p) / 2) / total), p))
            pos += len(p)
    return out


def _parse_order_columns(row, cols):
    """Assign tokens to 委托 columns by x, then read each field."""
    buckets = {name: [] for name, _ in cols}
    for cx, token in _row_tokens(row):
        name = min(cols, key=lambda kv: abs(kv[1] - cx))[0]
        buckets[name].append(token)

    def joined(name):
        return " ".join(buckets.get(name, []))

    def first(pattern, text):
        m = re.search(pattern, text)
        return m.group(0) if m else None

    full = " ".join(e["text"] for e in row)
    code = first(r"(?<!\d)\d{6}(?!\d)", joined("code")) or first(
        r"(?<!\d)\d{6}(?!\d)", full)
    if not code:
        return None
    return {
        "code": code,
        "name": first(r"[\u4e00-\u9fa5A-Za-z]{2,12}", joined("name")),
        "operation": ("买入" if "买入" in joined("op")
                      else "卖出" if "卖出" in joined("op") else None),
        "status": next((s for s in ORDER_STATUSES if s in joined("status")), None),
        "date": first(r"\d{8}", joined("date")),
        "time": first(r"\d{2}:\d{2}:\d{2}", joined("time")),
        "qty": first(r"-?\d+", joined("qty")),
        "cancel_qty": first(r"-?\d+", joined("cancel")),
        "price": first(r"-?\d+\.\d+", joined("price")),
        "fill_price": first(r"-?\d+\.\d+", joined("fill")),
        "contract": first(r"-?\d+", joined("contract")),
        "text": full,
    }


def _parse_order_text(text):
    """Fallback parser: read a 委托 row from its concatenated text."""
    m = re.search(r"(?<!\d)(\d{6})(?!\d)", text)
    code = m.group(1) if m else None
    name = None
    for m in re.finditer(r"[\u4e00-\u9fa5A-Za-z]{2,12}", text):
        t = m.group(0)
        if t not in ("买入", "卖出", "备注", "操作", "委托日期", "委托时间",
                     "证券代码", "证券名称") and t not in ORDER_STATUSES:
            name = t
            break
    if not name and code:
        m = re.search(re.escape(code) + r"\s+([\u4e00-\u9fa5A-Za-z]{2,12})", text)
        if m:
            name = m.group(1)
    op = "买入" if "买入" in text else ("卖出" if "卖出" in text else None)
    status = next((s for s in ORDER_STATUSES if s in text), None)
    date = re.search(r"(\d{8})", text)
    tm = re.search(r"(\d{2}:\d{2}:\d{2})", text)
    qty = cancel = price = fill = contract = None
    if status:
        after = text.split(status, 1)[1]
        toks = re.findall(r"-?\d+(?:\.\d+)?", after)
        i = 0
        if i < len(toks) and "." not in toks[i]:
            qty = toks[i]
            i += 1
        if i < len(toks) and "." not in toks[i]:
            cancel = toks[i]
            i += 1
        if i < len(toks) and "." in toks[i]:
            price = toks[i]
            i += 1
        if i < len(toks) and "." in toks[i]:
            fill = toks[i]
            i += 1
        if i < len(toks) and "." not in toks[i]:
            contract = toks[i]
    return {"code": code, "name": name, "operation": op, "status": status,
            "date": date.group(1) if date else None,
            "time": tm.group(1) if tm else None,
            "qty": qty, "cancel_qty": cancel,
            "price": price, "fill_price": fill,
            "contract": contract, "text": text}


def parse_orders(entries):
    """Parse the 委托 table into structured rows (columns first, text fallback)."""
    rows = _rows(entries)
    cols = _header_columns(rows)
    out = []
    for row in rows:
        text = " ".join(e["text"] for e in row)
        if not re.search(r"(?<!\d)\d{6}(?!\d)", text):
            continue
        parsed = _parse_order_columns(row, cols) if cols else None
        fallback = _parse_order_text(text)
        if parsed:
            for key in ("name", "operation", "status", "date", "time", "qty",
                        "cancel_qty", "price", "fill_price", "contract"):
                if parsed.get(key) is None:
                    parsed[key] = fallback.get(key)
        else:
            parsed = fallback
        if parsed.get("code"):
            out.append(parsed)
    return out


def parse_positions(entries):
    """Parse the 持仓 table into code/name/numbers rows."""
    out = []
    for row in _rows(entries):
        text = " ".join(e["text"] for e in row)
        m = re.search(r"(?<!\d)(\d{6})(?!\d)", text)
        if not m:
            continue
        code = m.group(1)
        name = None
        for e in row:
            t = e["text"].strip()
            if re.fullmatch(r"[\u4e00-\u9fa5A-Za-z]{2,8}", t) and t not in (
                    "持仓", "证券代码", "证券名称", "市价", "盈亏", "当日盈亏",
                    "浮动盈亏(%)", "实际数量", "股票余额", "可用余额", "冻结数量", "成本价"):
                name = t
                break
        if not name:
            m2 = re.search(re.escape(code) + r"\s+([\u4e00-\u9fa5]{2,8})", text)
            if m2:
                name = m2.group(1)
        after = text.split(code, 1)[1]
        nums = re.findall(r"-?\d+(?:\.\d+)?", after)
        out.append({"code": code, "name": name, "numbers": nums, "text": text})
    return out


def read_account(entries):
    """Parse the left account summary block."""
    out = {}
    for key in ("总资产", "总市值", "总盈亏", "当日盈亏",
                "资金余额", "可取金额", "可用金额"):
        out[key] = _value_near(entries, key, r"(-?\d+(?:\.\d+)?)")
    out["risk"] = next((e["text"] for e in entries if "风险测评" in e["text"]), None)
    out["lines"] = [e["text"] for e in entries]
    return out
