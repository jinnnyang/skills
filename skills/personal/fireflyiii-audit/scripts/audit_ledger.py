#!/usr/bin/env python3
"""Read-only Firefly III ledger audit.

This helper performs only HTTP GET requests. It reuses the read-only client and
configuration resolver from the sibling `fireflyiii-admin/scripts/ff.py` skill,
fetches a snapshot, and checks ledger invariants plus risk-based exceptions.

No POST, PUT, PATCH or DELETE request is implemented.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import sys
from collections import defaultdict
from datetime import date, datetime, timedelta
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from typing import Any

EXIT_OK, EXIT_USAGE, EXIT_CONFIG, EXIT_CHECK, EXIT_HTTP = 0, 1, 2, 3, 4
MAX_PAGES = 100
ZERO = Decimal("0")
CENT = Decimal("0.01")
INV_CATEGORY = "投资/市值变动"
INV_LOSS = "投资损失/未实现"
INV_GAIN = "投资收益/未实现"
ADJ_ACCOUNTS = ("账务调整", "收入/对账调整", "对账调整")
ADJ_REASON_WORDS = ("对账调整", "重估", "折旧", "减值", "期初", "盘盈", "盘亏", "报废", "处置")


def dec(value: Any) -> Decimal:
    if value in (None, ""):
        return ZERO
    return Decimal(str(value))


def q2(value: Any) -> Decimal:
    return dec(value).quantize(CENT, rounding=ROUND_HALF_UP)


def money(value: Any) -> str:
    return f"{dec(value):.2f}"


def find_ff_py(explicit: str | None = None) -> Path:
    candidates: list[Path] = []
    if explicit:
        candidates.append(Path(explicit).expanduser())
    env_path = os.environ.get("FIREFLY_III_FF_PY")
    if env_path:
        candidates.append(Path(env_path).expanduser())
    here = Path(__file__).resolve()
    candidates.extend([
        here.parents[2] / "fireflyiii-admin" / "scripts" / "ff.py",
        Path.home() / ".prime" / "agent" / "skills" / "fireflyiii-admin" / "scripts" / "ff.py",
        Path.home() / "Documents" / "skills" / "skills" / "personal" / "fireflyiii-admin" / "scripts" / "ff.py",
    ])
    for path in candidates:
        if path.is_file():
            return path
    raise AuditError(
        "找不到 fireflyiii-admin/scripts/ff.py。"
        "请安装 fireflyiii-admin 技能，或用 --ff-py 指定该脚本路径。",
        EXIT_CONFIG,
    )


def load_ff_module(path: Path):
    spec = importlib.util.spec_from_file_location("fireflyiii_admin_ff", str(path))
    if spec is None or spec.loader is None:
        raise AuditError(f"无法加载 ff.py：{path}", EXIT_CONFIG)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class AuditError(Exception):
    def __init__(self, message: str, exit_code: int = EXIT_USAGE) -> None:
        super().__init__(message)
        self.exit_code = exit_code


def get_only(client, endpoint: str, params: dict[str, Any] | None = None):
    """Single read-only gateway: this module never sends a non-GET request."""
    return client.request("GET", endpoint, params=params)


def require_pagination(payload: dict, endpoint: str) -> dict:
    pg = (payload.get("meta") or {}).get("pagination")
    if not isinstance(pg, dict) or pg.get("total") is None or pg.get("total_pages") is None:
        raise AuditError(f"GET {endpoint} 缺少完整 pagination 元数据，拒绝使用可能截断的数据", EXIT_HTTP)
    return pg


def get_pages(client, endpoint: str, params: dict[str, Any] | None = None) -> list[dict]:
    """GET all pages and fail closed on missing metadata or page limits.

    Every response must carry meta.pagination; reaching MAX_PAGES before the
    reported last page is a hard failure. Transaction total is validated by
    fetch_snapshot against journal/group counts.
    """
    base = dict(params or {})
    limit = int(base.pop("limit", 100))
    base.pop("page", None)
    out: list[dict] = []
    page = 1
    total_pages = None
    while True:
        query = dict(base)
        query.update({"limit": limit, "page": page})
        status, payload = get_only(client, endpoint, params=query)
        if status >= 400:
            raise AuditError(f"GET {endpoint} 失败：HTTP {status}，返回：{str(payload)[:300]}", EXIT_HTTP)
        if not isinstance(payload, dict) or "data" not in payload:
            raise AuditError(f"GET {endpoint} 返回格式异常：{str(payload)[:300]}", EXIT_HTTP)
        chunk = payload.get("data") or []
        if isinstance(chunk, dict):
            chunk = [chunk]
        out.extend(chunk)
        pg = require_pagination(payload, endpoint)
        total_pages = int(pg.get("total_pages"))
        if page >= total_pages:
            break
        page += 1
        if page > MAX_PAGES:
            raise AuditError(
                f"GET {endpoint} 超过 {MAX_PAGES} 页，拒绝使用被截断的数据", EXIT_HTTP
            )
    return out


def fetch_snapshot(start: str, end: str, ff_py: str | None, config_path: str | None) -> dict:
    try:
        ff = load_ff_module(find_ff_py(ff_py))
        cfg = ff.load_config(config_path)
        client = ff.Client(cfg)
    except Exception as exc:
        if exc.__class__.__name__ == "FfError":
            raise AuditError(str(exc), EXIT_CONFIG) from exc
        raise
    accounts = get_pages(client, "v1/accounts", {"type": "all"})
    # type=all is required: the default transaction endpoint excludes opening
    # balance and reconciliation entries in Firefly III.
    status, payload = get_only(client, "v1/transactions", params={"type": "all", "limit": 100, "page": 1})
    if status >= 400 or not isinstance(payload, dict) or "data" not in payload:
        raise AuditError(f"GET v1/transactions 失败：HTTP {status}，返回：{str(payload)[:300]}", EXIT_HTTP)
    transactions = list(payload.get("data") or [])
    pg = require_pagination(payload, "v1/transactions")
    total = pg.get("total")
    total_pages = int(pg.get("total_pages"))
    page = 1
    while page < total_pages:
        page += 1
        if page > MAX_PAGES:
            raise AuditError(f"GET v1/transactions 超过 {MAX_PAGES} 页，拒绝使用被截断的数据", EXIT_HTTP)
        status, payload = get_only(client, "v1/transactions", params={"type": "all", "limit": 100, "page": page})
        if status >= 400 or not isinstance(payload, dict) or "data" not in payload:
            raise AuditError(f"GET v1/transactions 第 {page} 页失败：HTTP {status}", EXIT_HTTP)
        require_pagination(payload, "v1/transactions")
        transactions.extend(payload.get("data") or [])
    journal_count = sum(
        len(((t.get("attributes") or {}).get("transactions")) or []) for t in transactions
    )
    if total is not None and int(total) not in (journal_count, len(transactions)):
        raise AuditError(
            f"v1/transactions 分页校验失败：API total={total}，实际分录 {journal_count} / 交易组 {len(transactions)}",
            EXIT_HTTP,
        )
    attachments = get_pages(client, "v1/attachments")

    status, ug_payload = get_only(client, "v1/user-groups", params={"limit": 10})
    user_groups = ug_payload.get("data", []) if status < 400 and isinstance(ug_payload, dict) else []

    status, summary = get_only(client, "v1/summary/basic", params={"start": start, "end": end})
    if status >= 400 or not isinstance(summary, dict):
        summary = None

    return {
        "meta": {
            "generated_at": datetime.now().astimezone().isoformat(timespec="seconds"),
            "start": start,
            "end": end,
        },
        "accounts": accounts,
        "transactions": transactions,
        "attachments": attachments,
        "user_groups": user_groups,
        "summary": summary,
    }


class Findings:
    def __init__(self) -> None:
        self.rows: list[dict[str, Any]] = []
        self.notes: list[str] = []

    def add(
        self,
        rule: str,
        severity: str,
        title: str,
        detail: str,
        refs: list[str] | None = None,
        amount: Any = None,
    ) -> None:
        self.rows.append({
            "rule": rule,
            "severity": severity,
            "title": title,
            "detail": detail,
            "refs": refs or [],
            "amount": None if amount is None else money(amount),
        })


def normalize_split(group: dict, split: dict) -> dict:
    return {
        "group_id": str(group.get("id", "")),
        "journal_id": str(split.get("transaction_journal_id", "")),
        "attrs": split,
    }


def iter_splits(groups: list[dict]) -> list[dict]:
    out: list[dict] = []
    for group in groups:
        attrs = group.get("attributes") or {}
        for split in attrs.get("transactions") or []:
            out.append(normalize_split(group, split))
    return out


def account_deltas(splits: list[dict]) -> defaultdict[str, Decimal]:
    deltas: defaultdict[str, Decimal] = defaultdict(lambda: ZERO)
    for sp in splits:
        s = sp["attrs"]
        amount = dec(s.get("amount"))
        src = s.get("source_id")
        dst = s.get("destination_id")
        if src is not None:
            deltas[str(src)] -= amount
        if dst is not None:
            deltas[str(dst)] += amount
    return deltas


OPENING_TYPES = ("opening balance", "opening_balance")
STRUCTURAL_TYPES = OPENING_TYPES + ("reconciliation",)


def check_balance_identity(amap: dict[str, dict], splits: list[dict], f: Findings) -> None:
    """Check current_balance against all transactions (including opening balance).

    Firefly may either include opening-balance transactions in /transactions
    (type=all) or expose only the account opening_balance field. Accept either
    identity, but never add both together.
    """
    deltas_all = account_deltas(splits)
    non_open = [sp for sp in splits if sp["attrs"].get("type") not in OPENING_TYPES]
    deltas_non_open = account_deltas(non_open)
    mismatches: list[tuple[str, dict, Decimal, Decimal, Decimal]] = []
    for aid, a in amap.items():
        if a.get("type") not in ("asset", "liabilities", "liability"):
            continue
        current = dec(a.get("current_balance"))
        calc_all = deltas_all.get(aid, ZERO)
        calc_alt = dec(a.get("opening_balance")) + deltas_non_open.get(aid, ZERO)
        if abs(current - calc_all) > CENT and abs(current - calc_alt) > CENT:
            mismatches.append((aid, a, current, calc_all, calc_alt))
    for aid, a, current, calc_all, calc_alt in mismatches[:20]:
        f.add(
            "FRA-01", "P0", "账户余额恒等式不一致",
            f"账户 {aid}「{a.get('name')}」current_balance={money(current)}；"
            f"全部分录合计={money(calc_all)}，opening_balance+非期初分录={money(calc_alt)}",
            refs=[aid], amount=current - calc_all,
        )
    if len(mismatches) > 20:
        f.notes.append(f"FRA-01 另有 {len(mismatches) - 20} 个账户不一致未逐条列出。")


def balances_at_end(amap: dict[str, dict], splits: list[dict], end_date: str) -> defaultdict[str, Decimal]:
    deltas: defaultdict[str, Decimal] = defaultdict(lambda: ZERO)
    opening_touched: set[str] = set()
    for sp in splits:
        s = sp["attrs"]
        if str(s.get("date") or "")[:10] > end_date:
            continue
        amount = dec(s.get("amount"))
        if s.get("source_id") is not None:
            sid = str(s["source_id"])
            deltas[sid] -= amount
            if s.get("type") in OPENING_TYPES:
                opening_touched.add(sid)
        if s.get("destination_id") is not None:
            did = str(s["destination_id"])
            deltas[did] += amount
            if s.get("type") in OPENING_TYPES:
                opening_touched.add(did)
    # Fallback for instances whose API does not expose opening-balance
    # journals: replay account opening_balance when it falls on/before end.
    for aid, a in amap.items():
        if aid in opening_touched:
            continue
        ob = a.get("opening_balance")
        if ob in (None, ""):
            continue
        ob_date = str(a.get("opening_balance_date") or "")[:10]
        if not ob_date or ob_date <= end_date:
            deltas[aid] += dec(ob)
    return deltas


def _net_worth_include(a: dict) -> bool:
    return bool(a.get("include_net_worth", True)) and bool(a.get("active", True))


def _liability_contribution(a: dict, balance: Decimal) -> Decimal:
    # debit = we owe; credit = someone owes us. Normalize to a signed
    # contribution so a positive/negative API sign does not flip net worth.
    direction = str(a.get("liability_direction") or "debit").lower()
    if direction == "credit":
        return abs(balance)
    return -abs(balance)


def check_net_worth(
    amap: dict[str, dict], splits: list[dict], summary: dict | None, end_date: str, f: Findings
) -> dict[str, Any]:
    balances = balances_at_end(amap, splits, end_date)
    assets = ZERO
    liabs_raw = ZERO
    liabs_norm = ZERO
    for aid, a in amap.items():
        if not _net_worth_include(a):
            continue
        typ = a.get("type")
        if typ in ("asset", "liabilities", "liability"):
            bal = balances.get(aid, ZERO)
            if typ == "asset":
                assets += bal
            else:
                liabs_raw += bal
                liabs_norm += _liability_contribution(a, bal)
                direction = str(a.get("liability_direction") or "debit").lower()
                if direction == "debit" and bal > CENT:
                    f.add(
                        "FRA-02", "P2", "负债账户在借方方向下为正余额",
                        f"账户 {aid}「{a.get('name')}」liability_direction=debit，"
                        f"余额 {money(bal)}；请核对是否超还、方向填错或账户类型错误。",
                        refs=[aid], amount=bal,
                    )
                elif direction == "credit" and bal < -CENT:
                    f.add(
                        "FRA-02", "P2", "负债账户在贷方方向下为负余额",
                        f"账户 {aid}「{a.get('name')}」liability_direction=credit，"
                        f"余额 {money(bal)}；请核对方向或账户类型。",
                        refs=[aid], amount=bal,
                    )
    calc_norm = assets + liabs_norm
    calc_raw = assets + liabs_raw
    result = {
        "assets": assets,
        "liabilities": liabs_norm,
        "net_worth": calc_norm,
        "summary_net_worth": None,
        "end_date": end_date,
    }
    if not summary:
        f.notes.append("summary/basic 不可用，未执行 FRA-02 交叉核对。")
        return result

    nw_keys = [k for k in summary.keys() if k.startswith("net-worth-in-")]
    if nw_keys:
        item = summary.get(nw_keys[0]) or {}
        api_value = dec(item.get("monetary_value"))
        result["summary_net_worth"] = api_value
        result["summary_currency_key"] = nw_keys[0]
        if abs(calc_norm - api_value) > CENT and abs(calc_raw - api_value) > CENT:
            f.add(
                "FRA-02", "P0", "净资产与 summary/basic 不一致",
                f"截至 {end_date} 账户合计净资产={money(calc_norm)}（原始符号口径 {money(calc_raw)}），"
                f"summary={money(api_value)}（{nw_keys[0]}）",
                amount=calc_norm - api_value,
            )
    else:
        f.notes.append("summary/basic 中没有 net-worth-in-* 键，未执行 FRA-02。")
    return result


def account_types(amap: dict[str, dict]) -> dict[str, str]:
    return {aid: str(a.get("type") or "") for aid, a in amap.items()}


def check_structure(amap: dict[str, dict], splits: list[dict], f: Findings) -> None:
    types = account_types(amap)
    for sp in splits:
        s = sp["attrs"]
        typ = s.get("type")
        amount = dec(s.get("amount"))
        src = str(s.get("source_id") or "")
        dst = str(s.get("destination_id") or "")
        label = f"组 {sp['group_id']} / 分录 {sp['journal_id']}「{s.get('description') or ''}」"
        if typ in STRUCTURAL_TYPES:
            if amount <= ZERO:
                f.add("FRA-03", "P0", "结构性交易金额非正数", f"{label} type={typ!r} amount={amount}",
                      refs=[sp["group_id"]], amount=amount)
            continue
        if typ not in ("withdrawal", "deposit", "transfer"):
            f.add("FRA-03", "P0", "交易类型无效", f"{label} type={typ!r}", refs=[sp["group_id"]], amount=amount)
            continue
        if amount <= ZERO:
            f.add("FRA-03", "P0", "交易金额非正数", f"{label} amount={amount}", refs=[sp["group_id"]], amount=amount)
        if not src or not dst:
            f.add("FRA-03", "P0", "交易缺少来源或目标账户", f"{label} source={src!r} destination={dst!r}",
                  refs=[sp["group_id"]], amount=amount)
            continue
        if src == dst:
            f.add("FRA-03", "P1", "交易两端是同一账户", f"{label} account={src}", refs=[sp["group_id"]], amount=amount)
        st = types.get(src, "")
        dt = types.get(dst, "")
        if not st or not dt:
            f.add("FRA-03", "P1", "交易引用了未知账户", f"{label} source_type={st!r} destination_type={dt!r}",
                  refs=[sp["group_id"]], amount=amount)
            continue
        if typ == "transfer":
            if not (st == "asset" and dt == "asset"):
                f.add("FRA-03", "P1", "转账账户类型不符合规范",
                      f"{label} transfer {st}:{s.get('source_name')} → {dt}:{s.get('destination_name')}",
                      refs=[sp["group_id"]], amount=amount)
        elif typ == "withdrawal":
            if st not in ("asset", "liabilities", "liability"):
                f.add("FRA-03", "P1", "支出/还款的来源账户类型异常",
                      f"{label} {st}:{s.get('source_name')} → {dt}:{s.get('destination_name')}",
                      refs=[sp["group_id"]], amount=amount)
            if dt not in ("expense", "liabilities", "liability"):
                f.add("FRA-03", "P1", "支出/还款的目标账户类型异常",
                      f"{label} {st}:{s.get('source_name')} → {dt}:{s.get('destination_name')}",
                      refs=[sp["group_id"]], amount=amount)
            if st in ("liabilities", "liability"):
                f.add("FRA-03", "P2", "负债账户直接付款，需核对是否为借款支出/代付",
                      f"{label} {st}:{s.get('source_name')} → {dt}:{s.get('destination_name')}",
                      refs=[sp["group_id"]], amount=amount)
        elif typ == "deposit":
            if dt != "asset":
                f.add("FRA-03", "P1", "收入/放款的目标账户不是资产账户",
                      f"{label} {st}:{s.get('source_name')} → {dt}:{s.get('destination_name')}",
                      refs=[sp["group_id"]], amount=amount)
            if st not in ("revenue", "liabilities", "liability"):
                f.add("FRA-03", "P1", "收入/放款的来源账户类型异常",
                      f"{label} {st}:{s.get('source_name')} → {dt}:{s.get('destination_name')}",
                      refs=[sp["group_id"]], amount=amount)


def check_duplicates(splits: list[dict], materiality: Decimal, f: Findings) -> None:
    groups: defaultdict[tuple, list[dict]] = defaultdict(list)
    for sp in splits:
        s = sp["attrs"]
        key = (
            str(s.get("date") or "")[:10],
            s.get("type"),
            str(q2(s.get("amount"))),
            str(s.get("source_id")),
            str(s.get("destination_id")),
            str(s.get("description") or "").strip(),
        )
        groups[key].append(sp)
    for key, items in groups.items():
        if len(items) < 2:
            continue
        amount = dec(items[0]["attrs"].get("amount"))
        severity = "P1" if amount >= materiality else "P2"
        refs = sorted({x["group_id"] for x in items})
        details = "; ".join(
            f"组 {x['group_id']}/分录 {x['journal_id']} {x['attrs'].get('date','')[:10]} "
            f"{x['attrs'].get('type')} {money(x['attrs'].get('amount'))} "
            f"{x['attrs'].get('source_name')}→{x['attrs'].get('destination_name')} "
            f"{(x['attrs'].get('description') or '')[:40]}"
            for x in items
        )
        f.add("FRA-04", severity, "重复交易候选（同日期/类型/金额/两端账户/摘要）",
              f"{len(items)} 条：{details}", refs=refs, amount=amount)


def is_investment_split(s: dict) -> bool:
    tags = s.get("tags") or []
    desc = str(s.get("description") or "")
    names = f"{s.get('source_name') or ''} {s.get('destination_name') or ''}"
    return (
        s.get("category_name") == INV_CATEGORY
        or "未实现" in tags
        or "未实现" in names
        or INV_LOSS in names
        or INV_GAIN in names
    )


def check_investment_valuation(splits: list[dict], f: Findings) -> None:
    for sp in splits:
        s = sp["attrs"]
        if not is_investment_split(s):
            continue
        label = f"组 {sp['group_id']} / 分录 {sp['journal_id']}「{s.get('description') or ''}」"
        problems: list[str] = []
        tags = s.get("tags") or []
        names = f"{s.get('source_name') or ''} {s.get('destination_name') or ''}"
        if s.get("category_name") != INV_CATEGORY:
            problems.append(f"分类应为 {INV_CATEGORY}，实际 {s.get('category_name')!r}")
        if "未实现" not in tags:
            problems.append("缺少标签 未实现")
        if any(x in names for x in ("账务调整", "对账调整")):
            problems.append("使用了账务调整/对账调整账户")
        typ = s.get("type")
        if typ == "withdrawal":
            if not (s.get("source_id") and s.get("destination_name") == INV_LOSS):
                problems.append("下跌分录应为 持仓资产 → 投资损失/未实现")
        elif typ == "deposit":
            if not (s.get("source_name") == INV_GAIN and s.get("destination_id")):
                problems.append("上涨分录应为 投资收益/未实现 → 持仓资产")
        else:
            problems.append("投资市值变动不应使用 transfer")
        if problems:
            f.add("FRA-05", "P1", "投资市值变动分类不符合规则",
                  f"{label}：{'; '.join(problems)}", refs=[sp["group_id"]],
                  amount=s.get("amount"))


def check_adjustment_usage(splits: list[dict], materiality: Decimal, f: Findings) -> None:
    for sp in splits:
        s = sp["attrs"]
        names = f"{s.get('source_name') or ''} {s.get('destination_name') or ''}"
        if not any(x in names for x in ADJ_ACCOUNTS):
            continue
        desc = str(s.get("description") or "")
        if is_investment_split(s):
            # Investment valuation is handled (and reported) by FRA-05.
            continue
        allowed = any(word in desc for word in ADJ_REASON_WORDS)
        if allowed:
            continue
        amount = dec(s.get("amount"))
        severity = "P1" if amount >= materiality else "P2"
        f.add("FRA-06", severity, "账务调整/对账调整用途缺少明确依据",
              f"组 {sp['group_id']}/分录 {sp['journal_id']}「{desc[:60]}」"
              f" {s.get('source_name')}→{s.get('destination_name')} ¥{money(amount)}；"
              f"摘要未包含允许的调整原因词",
              refs=[sp["group_id"]], amount=amount)


def check_category_hygiene(splits: list[dict], f: Findings) -> None:
    missing = []
    tr_with_cat = []
    for sp in splits:
        s = sp["attrs"]
        typ = s.get("type")
        cat = s.get("category_name")
        if typ in STRUCTURAL_TYPES:
            continue
        if typ == "transfer":
            if s.get("category_id") or cat:
                tr_with_cat.append(sp)
        elif not s.get("category_id") or not cat or cat == "未分类":
            missing.append(sp)
    if missing:
        total = sum((dec(x["attrs"].get("amount")) for x in missing), ZERO)
        sample = "; ".join(
            f"组{x['group_id']} {x['attrs'].get('date','')[:10]} {x['attrs'].get('type')} "
            f"¥{money(x['attrs'].get('amount'))} {(x['attrs'].get('description') or '')[:25]}"
            for x in missing[:6]
        )
        f.add("FRA-07", "P2", "非转账交易缺少分类",
              f"{len(missing)} 条，合计 ¥{money(total)}；示例：{sample}", amount=total)
    if tr_with_cat:
        sample = "; ".join(
            f"组{x['group_id']} {x['attrs'].get('description') or ''}（分类 {x['attrs'].get('category_name')}）"
            for x in tr_with_cat[:6]
        )
        f.add("FRA-08", "P2", "转账交易挂了分类", f"{len(tr_with_cat)} 条：{sample}",
              refs=sorted({x["group_id"] for x in tr_with_cat}))


def check_currency(amap: dict[str, dict], splits: list[dict], user_groups: list[dict], f: Findings) -> str | None:
    primary = None
    if user_groups:
        primary = (user_groups[0].get("attributes") or {}).get("primary_currency_code")
    if not primary:
        f.notes.append("未取到 user group 主币种，跳过 FRA-09。")
        return None
    bad_accounts = [
        (aid, a) for aid, a in amap.items()
        if a.get("include_net_worth") and a.get("currency_code") and a.get("currency_code") != primary
    ]
    if bad_accounts:
        f.add("FRA-09", "P2", "计入净资产的账户不是主币种",
              "; ".join(f"{aid}「{a.get('name')}」{a.get('currency_code')}" for aid, a in bad_accounts[:8]),
              refs=[aid for aid, _ in bad_accounts[:8]])
    bad_splits = []
    for sp in splits:
        s = sp["attrs"]
        if s.get("currency_code") and s.get("currency_code") != primary:
            bad_splits.append(sp)
        elif dec(s.get("foreign_amount")) != ZERO:
            bad_splits.append(sp)
    if bad_splits:
        f.add("FRA-09", "P2", "存在非主币种或外币交易",
              f"{len(bad_splits)} 条；示例：" + "; ".join(
                  f"组{x['group_id']} {x['attrs'].get('currency_code')} {x['attrs'].get('description') or ''}"
                  for x in bad_splits[:6]
              ),
              refs=[x["group_id"] for x in bad_splits[:6]])
    return primary


def check_evidence(
    splits: list[dict], attachments: list[dict], materiality: Decimal, f: Findings
) -> dict[str, int]:
    journal_att: set[str] = set()
    account_att: set[str] = set()
    for item in attachments:
        attrs = item.get("attributes") or {}
        if attrs.get("attachable_type") == "TransactionJournal":
            journal_att.add(str(attrs.get("attachable_id")))
        elif attrs.get("attachable_type") == "Account":
            account_att.add(str(attrs.get("attachable_id")))
    large = [
        sp for sp in splits
        if sp["attrs"].get("type") not in STRUCTURAL_TYPES
        and dec(sp["attrs"].get("amount")) >= materiality
    ]
    missing = [sp for sp in large if sp["journal_id"] not in journal_att]
    if missing:
        sample = "; ".join(
            f"组{x['group_id']}/分录{x['journal_id']} {x['attrs'].get('date','')[:10]} "
            f"¥{money(x['attrs'].get('amount'))} {(x['attrs'].get('description') or '')[:25]}"
            for x in missing[:8]
        )
        f.add("FRA-10", "P2", "大额交易缺少分录级凭证",
              f"{len(missing)}/{len(large)} 条大额分录（≥¥{money(materiality)}）没有 "
              f"TransactionJournal 附件；示例：{sample}",
              refs=[x["group_id"] for x in missing[:8]])
    return {"journal_attachments": len(journal_att), "account_attachments": len(account_att),
            "large_splits": len(large), "large_without_journal_attachment": len(missing)}


def check_negative_assets(amap: dict[str, dict], f: Findings) -> None:
    bad = [
        (aid, a) for aid, a in amap.items()
        if a.get("type") == "asset" and dec(a.get("current_balance")) < -CENT
        and a.get("account_role") != "ccAsset"
    ]
    if bad:
        f.add("FRA-11", "P2", "非信用卡资产账户出现负余额",
              "; ".join(f"{aid}「{a.get('name')}」{a.get('current_balance')}" for aid, a in bad[:8]),
              refs=[aid for aid, _ in bad[:8]])


def run_audit(snapshot: dict, materiality: Decimal) -> dict:
    accounts = snapshot.get("accounts") or []
    transactions = snapshot.get("transactions") or []
    attachments = snapshot.get("attachments") or []
    user_groups = snapshot.get("user_groups") or []
    summary = snapshot.get("summary")

    amap = {str(a.get("id")): (a.get("attributes") or {}) for a in accounts}
    splits = iter_splits(transactions)
    f = Findings()

    meta = snapshot.get("meta") or {}
    end_date = str(meta.get("end") or date.today().isoformat())[:10]

    check_balance_identity(amap, splits, f)
    nw = check_net_worth(amap, splits, summary, end_date, f)
    check_structure(amap, splits, f)
    check_duplicates(splits, materiality, f)
    check_investment_valuation(splits, f)
    check_adjustment_usage(splits, materiality, f)
    check_category_hygiene(splits, f)
    primary = check_currency(amap, splits, user_groups, f)
    evidence_stats = check_evidence(splits, attachments, materiality, f)
    check_negative_assets(amap, f)

    verdict = "FAIL" if any(row["severity"] in ("P0", "P1") for row in f.rows) else "PASS"
    severity_counts = {sev: sum(1 for r in f.rows if r["severity"] == sev) for sev in ("P0", "P1", "P2")}
    return {
        "meta": snapshot.get("meta") or {},
        "verdict": verdict,
        "scope": {
            "accounts": len(accounts),
            "transaction_groups": len(transactions),
            "splits": len(splits),
            "attachments": len(attachments),
            "primary_currency": primary,
            "materiality": money(materiality),
        },
        "summary": {
            "assets": money(nw["assets"]),
            "liabilities": money(nw["liabilities"]),
            "net_worth": money(nw["net_worth"]),
            "summary_net_worth": None if nw.get("summary_net_worth") is None else money(nw["summary_net_worth"]),
            "severity_counts": severity_counts,
            "evidence": evidence_stats,
        },
        "findings": sorted(f.rows, key=lambda r: {"P0": 0, "P1": 1, "P2": 2}.get(r["severity"], 9)),
        "notes": f.notes,
    }


def print_human(result: dict) -> None:
    print("Firefly III 只读账本审计")
    print(f"结论: {result['verdict']}")
    meta = result["meta"]
    if meta:
        print(f"期间: {meta.get('start','?')} ~ {meta.get('end','?')} | 快照: {meta.get('generated_at','?')}")
    scope = result["scope"]
    print(f"范围: 账户 {scope['accounts']} | 交易组 {scope['transaction_groups']} | 分录 {scope['splits']} | 附件 {scope['attachments']}")
    s = result["summary"]
    print(f"规模: 资产 {s['assets']} | 负债 {s['liabilities']} | 净资产 {s['net_worth']} | summary {s['summary_net_worth']}")
    print(f"重要性阈值: ¥{scope['materiality']} | P0/P1/P2: "
          f"{s['severity_counts']['P0']}/{s['severity_counts']['P1']}/{s['severity_counts']['P2']}")
    print("\n发现:")
    if not result["findings"]:
        print("  无")
    for row in result["findings"]:
        refs = f" refs={','.join(row['refs'])}" if row.get("refs") else ""
        print(f"  [{row['severity']}] {row['rule']} {row['title']}{refs}")
        print(f"       {row['detail']}")
    if result.get("notes"):
        print("\n限制/跳过的检查:")
        for note in result["notes"]:
            print(f"  - {note}")


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Firefly III 只读账本审计（只执行 GET）")
    parser.add_argument("--start", help="期间开始日期 YYYY-MM-DD；默认取 end 前 30 天")
    parser.add_argument("--end", help="期间结束日期 YYYY-MM-DD；默认今天")
    parser.add_argument("--materiality", default="1000", help="重要性阈值，默认 1000")
    parser.add_argument("--snapshot", help="读取已经保存的 snapshot.json（不访问 API）")
    parser.add_argument("--save-snapshot", help="把本次读取到的快照保存为 JSON")
    parser.add_argument("--ff-py", help="fireflyiii-admin/scripts/ff.py 路径（默认自动查找）")
    parser.add_argument("--config", help="传给 ff.py 的配置文件路径")
    parser.add_argument("--json", action="store_true", help="输出 JSON")
    return parser.parse_args(argv)


def main(argv: list[str]) -> int:
    args = parse_args(argv)
    today = date.today()
    try:
        end = date.fromisoformat(args.end) if args.end else today
        start = date.fromisoformat(args.start) if args.start else end - timedelta(days=30)
    except ValueError as exc:
        print(f"错误：日期格式应为 YYYY-MM-DD：{exc}", file=sys.stderr)
        return EXIT_USAGE
    if start >= end:
        print("错误：--start 必须早于 --end", file=sys.stderr)
        return EXIT_USAGE
    try:
        materiality = q2(args.materiality)
    except Exception as exc:
        print(f"错误：--materiality 无效：{exc}", file=sys.stderr)
        return EXIT_USAGE

    try:
        if args.snapshot:
            with open(args.snapshot, "r", encoding="utf-8") as fh:
                snapshot = json.load(fh)
        else:
            snapshot = fetch_snapshot(str(start), str(end), args.ff_py, args.config)
    except AuditError as exc:
        print(f"错误：{exc}", file=sys.stderr)
        return exc.exit_code
    except Exception as exc:
        if exc.__class__.__name__ == "FfError":
            print(f"错误：配置或连接失败：{exc}", file=sys.stderr)
            return EXIT_CONFIG
        print(f"错误：读取数据失败：{exc}", file=sys.stderr)
        return EXIT_USAGE

    if args.save_snapshot:
        Path(args.save_snapshot).write_text(json.dumps(snapshot, ensure_ascii=False, indent=2), encoding="utf-8")

    result = run_audit(snapshot, materiality)
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print_human(result)
    return EXIT_OK if result["verdict"] == "PASS" else EXIT_CHECK


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
