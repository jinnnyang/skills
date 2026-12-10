"""Order gate: preview, permission modes, explicit confirmation, one-time receipt."""
import hashlib
import json
import time
from datetime import datetime
from pathlib import Path

try:
    from zoneinfo import ZoneInfo
except ImportError:  # pragma: no cover
    ZoneInfo = None

import permissions

ROOT = Path(__file__).resolve().parents[1]
RECEIPTS = ROOT / "receipts"
AUDIT = permissions.AUDIT
ARMED = RECEIPTS / "armed.json"
CONFIRM_PHRASE = "确认下单"

AUTO = {
    "buy": {"buy", "cancel_buy"},
    "sell": {"sell", "cancel_sell"},
    "yolo": {"buy", "sell", "cancel_buy", "cancel_sell"},
}


class GateError(RuntimeError):
    pass


class PermissionDenied(GateError):
    pass


def _norm(value):
    if value is None:
        return None
    text = str(value).replace(",", "").strip()
    try:
        return f"{float(text):g}"
    except ValueError:
        return text


def _float(value):
    if value in (None, ""):
        return 0.0
    try:
        return float(str(value).replace(",", ""))
    except (TypeError, ValueError):
        return 0.0


def _amount(form):
    raw = form.get("amount")
    if raw not in (None, ""):
        try:
            return float(str(raw).replace(",", ""))
        except ValueError:
            pass
    return _float(form.get("price")) * _float(form.get("qty"))


def fingerprint(form):
    body = {k: _norm(form.get(k))
            for k in ("action", "code", "qty", "price", "mode")}
    return hashlib.sha256(
        json.dumps(body, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:16]


def make_preview(form, mode="preview_only", ttl=300):
    body = {k: v for k, v in form.items() if k not in ("preview", "png")}
    return {"token": fingerprint(form), "form": body, "mode": mode,
            "ts": int(time.time()), "ttl": ttl}


def check_confirmation(preview, user_text, now=None):
    now = now or int(time.time())
    if CONFIRM_PHRASE not in user_text:
        raise GateError(f"missing explicit phrase: {CONFIRM_PHRASE}")
    if now - preview["ts"] > preview["ttl"]:
        raise GateError("preview expired")
    if preview["token"] not in user_text:
        raise GateError("confirmation does not reference this preview token")
    return True


def should_submit(preview, user_text, simulate=False, now=None):
    if simulate:
        return True
    return check_confirmation(preview, user_text, now)


def assert_form_unchanged(preview, form):
    if fingerprint(form) != preview.get("token"):
        raise GateError("form changed since preview")


def write_receipt(preview):
    RECEIPTS.mkdir(exist_ok=True)
    p = RECEIPTS / f"{preview['token']}.json"
    p.write_text(json.dumps({**preview, "written": int(time.time())}, ensure_ascii=False))
    return p


def verify_receipt(token, max_age=600):
    p = RECEIPTS / f"{token}.json"
    if not p.exists():
        return False
    data = json.loads(p.read_text())
    p.unlink()
    return int(time.time()) - data["written"] <= max_age


def armed():
    if not ARMED.exists():
        return {}
    try:
        return json.loads(ARMED.read_text())
    except (json.JSONDecodeError, OSError):
        return {}


def arm(kind, token="", **extra):
    RECEIPTS.mkdir(exist_ok=True)
    data = {"kind": kind, "token": token, "ts": int(time.time())}
    data.update(extra)
    ARMED.write_text(json.dumps(data))
    return ARMED


def check_armed(kind=None, max_age=120, consume=False):
    data = armed()
    if not data:
        return False
    if kind and data.get("kind") != kind:
        return False
    if int(time.time()) - int(data.get("ts", 0)) > max_age:
        return False
    if consume:
        ARMED.unlink(missing_ok=True)
    return True


def clear_armed():
    ARMED.unlink(missing_ok=True)


_PENDING = {}


def set_pending(form, action, preview):
    _PENDING.clear()
    _PENDING.update({"form": dict(form), "action": action, "preview": preview,
                     "quote_price": form.get("quote_price")})


def get_pending():
    return dict(_PENDING) if _PENDING else None


def clear_pending():
    _PENDING.clear()


def audit(event, action, form, decision, reason="", mode=None, extra=None):
    AUDIT.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(decision, dict):
        mode = mode or decision.get("mode")
        reason = reason or decision.get("reason", "")
        decision = decision.get("decision")
    record = {
        "ts": time.time(),
        "at": datetime.now().isoformat(timespec="seconds"),
        "event": event,
        "action": action,
        "mode": mode,
        "code": form.get("code"),
        "qty": form.get("qty"),
        "price": form.get("price"),
        "amount": _amount(form),
        "decision": decision,
        "reason": reason,
    }
    if extra:
        record.update(extra)
    with AUDIT.open("a") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")
    return record


def audit_stats(now=None):
    now = now or datetime.now()
    day = now.strftime("%Y-%m-%d")
    orders = 0
    buy_value = 0.0
    if not AUDIT.exists():
        return {"orders": 0, "buy_value": 0.0}
    for line in AUDIT.read_text().splitlines():
        try:
            record = json.loads(line)
        except json.JSONDecodeError:
            continue
        if record.get("event") != "submitted":
            continue
        if not str(record.get("at", "")).startswith(day):
            continue
        orders += 1
        if record.get("action") == "buy":
            buy_value += _float(record.get("amount"))
    return {"orders": orders, "buy_value": buy_value}


def in_trading_hours(now=None):
    now = now or datetime.now()
    if now.tzinfo is not None and ZoneInfo:
        now = now.astimezone(ZoneInfo("Asia/Shanghai"))
    if now.weekday() >= 5:
        return False
    minutes = now.hour * 60 + now.minute
    return 9 * 60 + 30 <= minutes <= 11 * 60 + 30 or 13 * 60 <= minutes <= 15 * 60


def check_limits(action, form, limits, quote_price=None, now=None):
    errors = []
    warnings = []
    if action not in ("buy", "sell"):
        return errors, warnings

    code = str(form.get("code") or "").strip()
    allowed = limits.get("allowed_codes") or []
    if allowed and code not in allowed:
        errors.append(f"code {code or '?'} not in allowed_codes")

    amount = _amount(form)
    max_value = _float(limits.get("max_order_value"))
    if max_value and amount > max_value:
        errors.append(f"order value {amount:.2f} > max_order_value {max_value:.2f}")

    if action == "buy":
        max_daily = _float(limits.get("max_daily_buy_value"))
        if max_daily:
            used = audit_stats(now)["buy_value"]
            if used + amount > max_daily:
                errors.append(
                    f"daily buy value {used + amount:.2f} > max_daily_buy_value {max_daily:.2f}")

    max_orders = int(limits.get("max_orders_per_day") or 0)
    if max_orders:
        used = audit_stats(now)["orders"]
        if used + 1 > max_orders:
            errors.append(f"daily orders {used + 1} > max_orders_per_day {max_orders}")

    deviation = _float(limits.get("max_price_deviation_pct"))
    price = _float(form.get("price"))
    quote = _float(quote_price)
    if deviation and price and quote:
        pct = abs(price / quote - 1) * 100
        if pct > deviation:
            errors.append(
                f"price {price:g} deviates {pct:.2f}% from quote {quote:g} > {deviation:g}%")
    elif deviation and price and not quote:
        warnings.append("quote price unavailable; deviation limit not checked")

    if limits.get("trading_hours_only") and not in_trading_hours(now):
        errors.append("outside trading hours (09:30-11:30, 13:00-15:00)")
    return errors, warnings


def authorize(action, form, *, quote_price=None, config=None, now=None, simulate=False):
    action = str(action or form.get("action") or "")
    cfg = config or permissions.load()
    mode = permissions.normalize_mode(cfg.get("mode", "ask"))
    if simulate:
        return {"decision": "allow", "mode": mode, "reason": "simulate", "warnings": []}
    if mode == "read":
        return {"decision": "deny", "mode": mode, "reason": "read-only mode", "warnings": []}

    errors, warnings = check_limits(action, form, cfg.get("limits", {}), quote_price, now)
    if mode == "ask":
        return {"decision": "ask", "mode": mode, "reason": "confirmation required",
                "warnings": warnings + errors}
    if action not in AUTO[mode]:
        return {"decision": "ask", "mode": mode,
                "reason": f"{action} not auto-allowed in {mode}",
                "warnings": warnings + errors}
    if errors:
        return {"decision": "deny", "mode": mode, "reason": "; ".join(errors),
                "warnings": warnings}
    return {"decision": "allow", "mode": mode, "reason": "auto", "warnings": warnings}
