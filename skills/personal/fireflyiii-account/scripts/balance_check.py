"""核验 fireflyiii-account 的记账决定。用法: python balance_check.py <决定.json>

只做本地检查，不发网络请求。科目映射读取同目录的 kj_map.json。
"""
import json
import re
import sys
from datetime import date
from decimal import Decimal
from pathlib import Path

KJ_MAP = json.loads((Path(__file__).parent / "kj_map.json").read_text(encoding="utf-8"))
AMOUNT = re.compile(r"^\d+\.\d{2}$")
WRITE_TYPES = {
    "withdrawal": ("asset", "expense"),
    "deposit": ("revenue", "asset"),
    "transfer": ("asset", "asset"),
}
REQUIRED = ("profile", "scenario", "date", "entries", "firefly_write")
WRITABLE_SCENARIOS = {"个人家庭": None, "小微企业": "L2-小企业"}


def check(decision: dict) -> list[str]:
    missing = [k for k in REQUIRED if k not in decision]
    if missing:
        return [f"缺少字段: {', '.join(missing)}"]
    scenario = decision["scenario"]
    if scenario not in WRITABLE_SCENARIOS:
        return [f"场景不支持写入: {scenario}"]
    try:
        date.fromisoformat(decision["date"])
    except ValueError:
        return [f"date 格式错误: {decision['date']!r}"]

    kj_table = KJ_MAP.get(WRITABLE_SCENARIOS[scenario]) or {}
    errors = []
    debit = Decimal("0")
    credit = Decimal("0")
    for e in decision["entries"]:
        amt = e.get("amount", "")
        if not AMOUNT.match(amt) or Decimal(amt) <= 0:
            errors.append(f"金额必须为正且两位小数: {amt!r}")
            continue
        if e.get("side") not in {"debit", "credit"}:
            errors.append(f"side 无效: {e.get('side')!r}")
            continue
        if kj_table:
            kj = kj_table.get(e.get("kj_code", ""))
            if kj is None:
                errors.append(f"科目编号不在映射表中: {e.get('kj_code')}")
            elif kj["status"] != "可映射":
                errors.append(f"科目 {e['kj_code']} 为「{kj['status']}」，不生成 Firefly 写入")
        value = Decimal(amt)
        if e["side"] == "debit":
            debit += value
        else:
            credit += value
    if debit != credit:
        errors.append(f"借贷不平: 借 {debit} 贷 {credit}")

    write = decision["firefly_write"]
    tx_type = write.get("type")
    if tx_type not in WRITE_TYPES:
        errors.append(f"firefly_write.type 无效: {tx_type!r}")
    else:
        src_t, dst_t = write.get("source_type"), write.get("destination_type")
        if (src_t, dst_t) != WRITE_TYPES[tx_type]:
            errors.append(f"{tx_type} 的两端类别应为 {WRITE_TYPES[tx_type]}，实际 ({src_t}, {dst_t})")
        if write.get("amount") != next(e["amount"] for e in decision["entries"] if e["side"] == "debit"):
            errors.append("firefly_write.amount 与借方金额不一致")
    return errors


def main(path: str) -> int:
    decision = json.loads(Path(path).read_text(encoding="utf-8"))
    errors = check(decision)
    if errors:
        print("核验失败:")
        for err in errors:
            print(f"- {err}")
        return 1
    print("核验通过")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
