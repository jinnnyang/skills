"""Permission modes and hard limits for THS order automation.

Config: config.json in the skill root (override with THS_CONFIG).
Modes: read, ask, buy, sell, yolo. Default is ask.
"""
import argparse
import json
import os
import re
from copy import deepcopy
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AUDIT = ROOT / "audit" / "decisions.jsonl"

MODES = ("read", "ask", "buy", "sell", "yolo")
ALIASES = {"all": "yolo", "readonly": "read"}

DEFAULT = {
    "mode": "ask",
    "limits": {
        "max_order_value": 5000,
        "max_daily_buy_value": 20000,
        "max_orders_per_day": 10,
        "max_price_deviation_pct": 3.0,
        "allowed_codes": [],
        "trading_hours_only": True,
    },
}


def config_path(path=None):
    if path:
        return Path(path)
    env = os.environ.get("THS_CONFIG")
    if env:
        return Path(env)
    return ROOT / "config.json"


def normalize_mode(mode):
    m = str(mode or "").strip().lower()
    m = ALIASES.get(m, m)
    if m not in MODES:
        raise ValueError(f"mode must be one of {', '.join(MODES)}; got {mode!r}")
    return m


def _merge(base, user):
    out = deepcopy(base)
    for key, value in (user or {}).items():
        if isinstance(value, dict) and isinstance(out.get(key), dict):
            out[key] = _merge(out[key], value)
        else:
            out[key] = value
    return out


def load(path=None):
    p = config_path(path)
    user = json.loads(p.read_text()) if p.exists() else {}
    cfg = _merge(DEFAULT, user)
    cfg["mode"] = normalize_mode(cfg.get("mode", "ask"))
    return cfg


def save(cfg, path=None):
    p = config_path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(cfg, ensure_ascii=False, indent=2) + "\n")
    tmp.chmod(0o600)
    os.replace(tmp, p)
    return p


def set_mode(mode, path=None):
    cfg = load(path)
    cfg["mode"] = normalize_mode(mode)
    save(cfg, path)
    return cfg


def parse_limit(key, raw):
    if key == "allowed_codes":
        codes = [c.strip() for c in str(raw).split(",") if c.strip()]
        for code in codes:
            if not re.fullmatch(r"\d{6}", code):
                raise ValueError(f"stock code must be 6 digits: {code!r}")
        return codes
    if key == "trading_hours_only":
        return str(raw).strip().lower() in ("1", "true", "yes", "on")
    if key == "max_orders_per_day":
        value = int(raw)
        if value < 0:
            raise ValueError("max_orders_per_day must be >= 0")
        return value
    value = float(raw)
    if value < 0:
        raise ValueError(f"{key} must be >= 0")
    return value


def set_limit(key, raw, path=None):
    if key not in DEFAULT["limits"]:
        raise ValueError(f"unknown limit: {key}")
    cfg = load(path)
    cfg["limits"][key] = parse_limit(key, raw)
    save(cfg, path)
    return cfg


def show(path=None):
    cfg = load(path)
    print(f"config: {config_path(path)}")
    print(json.dumps(cfg, ensure_ascii=False, indent=2))


def audit_tail(n=20):
    if not AUDIT.exists():
        print("no audit records")
        return
    lines = AUDIT.read_text().splitlines()[-n:]
    for line in lines:
        print(line)


def main(argv=None):
    parser = argparse.ArgumentParser(description="THS permission modes and limits")
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("show", help="show config")
    p_mode = sub.add_parser("mode", help="set mode: read/ask/buy/sell/yolo")
    p_mode.add_argument("mode")
    p_set = sub.add_parser("set", help="set a limit")
    p_set.add_argument("key")
    p_set.add_argument("value")
    sub.add_parser("reset", help="restore defaults")
    p_audit = sub.add_parser("audit", help="show recent audit records")
    p_audit.add_argument("--tail", type=int, default=20)
    args = parser.parse_args(argv)

    if args.cmd == "show":
        show()
    elif args.cmd == "mode":
        cfg = set_mode(args.mode)
        print(f"mode={cfg['mode']}")
    elif args.cmd == "set":
        cfg = set_limit(args.key, args.value)
        print(json.dumps(cfg, ensure_ascii=False, indent=2))
    elif args.cmd == "reset":
        save(DEFAULT)
        print("reset to defaults (mode=ask)")
    elif args.cmd == "audit":
        audit_tail(args.tail)


if __name__ == "__main__":
    main()
